#!/usr/bin/env python3
# rebase.py: 以新版官方 bundle 为基线增量重整词典(多版本指纹并存)
# 用法: rebase.py <app资源目录> <dict.json> <新版本号> [--force]
# 输出: 追加新版occ指纹(旧版保留)/归档死条目/待翻清单 ~/.ghd-zh/pending-<版本>.txt / 更新_meta.versions
import json, sys, os, re

REG_PRECEDERS = set("=([,:!&|?{;<>+-*%^~")
UI_KEYS = ("label","title","description","placeholder","aria-label","text","message","subtitle","header","button","tooltip","empty","error","success","caption","prompt","detail","children")
STALE_LIMIT = 2

def extract_strings(src):
    out = []
    i, n = 0, len(src)
    prev = ""
    while i < n:
        c = src[i]
        if c == "/" and i+1 < n and src[i+1] == "/":
            j = src.find(chr(10), i); i = n if j < 0 else j+1; continue
        if c == "/" and i+1 < n and src[i+1] == "*":
            j = src.find("*/", i); i = n if j < 0 else j+2; continue
        if c == "/" and prev in REG_PRECEDERS:
            j = i + 1; inclass = False
            while j < n:
                ch = src[j]
                if ch == chr(92): j += 2; continue
                if ch == chr(10): break
                if ch == "[": inclass = True
                elif ch == "]": inclass = False
                elif ch == "/" and not inclass: break
                j += 1
            i = j + 1; prev = "/"; continue
        if c in (chr(34), chr(39), chr(96)):
            q = c; j = i + 1
            while j < n:
                ch = src[j]
                if ch == chr(92): j += 2; continue
                if ch == q or ch == chr(10): break
                j += 1
            if j < n and src[j] == q:
                out.append((src[i:j+1], i, j+1))
                i = j + 1; prev = q; continue
            i += 1; prev = c; continue
        if not c.isspace(): prev = c
        i += 1
    return out

def is_codeish(s):
    inner = s[1:-1]
    if not inner: return True
    if any(t in inner for t in ("://", ".js", ".css", ".png", ".svg", ".json", ".git")): return True
    if re.match(r"^[a-z0-9_\-:.]+$", inner) and " " not in inner: return True
    if inner.startswith("#") or inner.startswith("."): return True
    return False

def looks_natural(inner):
    if not inner.strip(): return False
    if chr(92)+"n" in inner: return True
    words = inner.split()
    if len(words) >= 2 and re.match(r"^[A-Z]", inner): return True
    if "${" in inner and re.search(r"[a-zA-Z]", inner): return True
    return False

def match_occ(newsrc, en, old_occs):
    """在新bundle中为en定位新出现位置: 先指纹(含尾24容差), 失配则回退全部出现(标loose)"""
    occ_all = []
    i = 0
    while True:
        i = newsrc.find(en, i)
        if i < 0: break
        occ_all.append(i); i += len(en)
    if not occ_all:
        return [], False
    hits = []
    for pos in occ_all:
        cl = newsrc[max(0,pos-56):pos]; cr = newsrc[pos+len(en):pos+len(en)+56]
        for fp in old_occs:
            L, R = fp.get("l",""), fp.get("r","")
            if L == cl or R == cr:
                hits.append(pos); break
            if (len(L) >= 24 and cl.endswith(L[-24:])) or (len(R) >= 24 and cr[:24] == R[:24]):
                hits.append(pos); break
    if hits:
        return hits, False
    return occ_all, True

def main():
    res_dir, dict_path, ver = sys.argv[1], sys.argv[2], sys.argv[3]
    force = "--force" in sys.argv
    d = json.load(open(dict_path))
    meta = d.get("_meta", {})
    baseline = meta.get("baseline")
    if baseline == ver and not force:
        print(f"词典基线已是 {ver}, 无需 rebase (同版本强制重整加 --force)")
        return 0
    print(f"rebase: {baseline} -> {ver}")
    archived = {}
    stats = {"alive": 0, "loose": 0, "stale": 0, "archived": 0}
    for fname in ("main.js", "renderer.js"):
        if fname not in d: continue
        src = open(os.path.join(res_dir, fname), encoding="utf-8").read()
        keep = {}
        for en, v in d[fname].items():
            # 多版本制: 连续未命中以 stale_since 是否已存在判定(occ 保留不清)
            if v.get("stale_since"):
                streak = v.get("stale_streak", 1) + 1
            else:
                streak = 1
            hits, loose = match_occ(src, en, v.get("occ", []))
            if hits:
                # 多版本指纹追加: 新版指纹带版本标记加入, 旧版指纹原样保留, (l,r)去重, 上限16条超限丢最旧
                new_fps = [{"l": src[max(0,p-56):p], "r": src[p+len(en):p+len(en)+56], "v": ver} for p in sorted(set(hits))]
                old_fps = [fp for fp in v.get("occ", []) if (fp.get("l") or fp.get("r"))]
                seen = set(); merged = []
                for fp in old_fps + new_fps:
                    key = (fp.get("l",""), fp.get("r",""))
                    if key in seen: continue
                    seen.add(key); merged.append(fp)
                v["occ"] = merged[-16:] if len(merged) > 16 else merged
                v["since"] = v.get("since", baseline)
                v.pop("stale_since", None); v.pop("stale_streak", None)
                v["review"] = bool(loose)
                keep[en] = v
                stats["loose" if loose else "alive"] += 1
            else:
                v["stale_since"] = v.get("stale_since", ver)
                v["stale_streak"] = streak
                if streak >= STALE_LIMIT:
                    archived.setdefault(fname, {})[en] = v
                    stats["archived"] += 1
                else:
                    # 多版本制: occ 保留(旧版本仍需), 仅标记 stale
                    keep[en] = v
                    stats["stale"] += 1
        d[fname] = keep
    # 待翻清单: 新bundle的UI候选中词典未覆盖的
    pending_lines = []
    for fname in ("main.js", "renderer.js"):
        if fname not in d: continue
        src = open(os.path.join(res_dir, fname), encoding="utf-8").read()
        for lit, s, e in extract_strings(src):
            if lit in d[fname]: continue
            inner = lit[1:-1]
            if not inner or is_codeish(lit): continue
            ctx = src[max(0, s-48):s]
            keyed = any(re.search(r"[,{(\[]" + k + r":$", ctx) for k in UI_KEYS)
            if keyed or looks_natural(inner):
                if len(lit) < 300:
                    pending_lines.append(f"{fname}\t{lit}")
    home = os.path.expanduser("~/.ghd-zh")
    os.makedirs(home, exist_ok=True)
    pend_path = os.path.join(home, f"pending-{ver}.txt")
    open(pend_path, "w").write("\n".join(pending_lines))
    if archived:
        ap = os.path.join(home, "dict-archive.json")
        old = {}
        if os.path.exists(ap):
            old = json.load(open(ap))
        for f, m in archived.items():
            old.setdefault(f, {}).update(m)
        json.dump(old, open(ap, "w"), ensure_ascii=False, indent=1)
    # 多版本支持列表: 从旧 baseline 迁移, 增量登记 rebase 过的版本
    versions = list(meta.get("versions", []))
    if baseline and baseline not in versions: versions.append(baseline)
    if ver not in versions: versions.append(ver)
    d["_meta"] = {"baseline": ver, "versions": versions, "date": meta.get("date"), "rebased": __import__("datetime").date.today().isoformat(),
                  "entries": sum(len(v) for k, v in d.items() if k != "_meta"),
                  "compat": "多版本指纹并存: rebase 增量登记新版本指纹, 旧版本继续支持"}
    json.dump(d, open(dict_path, "w"), ensure_ascii=False, indent=1)
    print(f"结果: 存活 {stats['alive']} | 指纹失配保留待审 {stats['loose']} | 失踪保留 {stats['stale']} | 归档 {stats['archived']}")
    print(f"待翻清单: {pend_path} ({len(pending_lines)} 条)")
    return 0

if __name__ == "__main__":
    sys.exit(main())