#!/usr/bin/env python3
# v9: v8 + 失同步后全局重锚续扫
import json

def has_han(s): return any(0x4e00 <= ord(c) <= 0x9fff for c in s)

def common_prefix_len(a, b, limit):
    n = min(len(a), len(b), limit)
    step = 4096; i = 0
    while i < n:
        e = min(i + step, n)
        if a[i:e] != b[i:e]:
            for k in range(i, e):
                if a[k] != b[k]: return k
            return e
        i = e
    return n

def scan_back_quote(s, d):
    k = d
    while k >= 0:
        c = s[k]
        if c in ('"', "'", '`'):
            nb = 0; m = k - 1
            while m >= 0 and s[m] == '\\': nb += 1; m -= 1
            if nb % 2 == 0: return (c, k)
        k -= 1
    return None

def lit_from_start(s, q, k, max_len=600):
    j = k + 1
    while j < len(s) and j - k < max_len:
        ch = s[j]
        if ch == '\\': j += 2; continue
        if ch == q: return j + 1
        if ch == '\n': return None
        j += 1
    return None

def resync(off, zh, i, j):
    for skip in (0, 1024, 2048, 4096, 8192, 16384):
        a = i + skip
        seg = off[a:a+512]
        if len(seg) < 512: return None
        p = zh.find(seg, max(0, j - 8192), j + 131072)
        if p >= 0: return (a + 512, p + 512)
    return None

all_out = {}
for fname in ['main.js', 'renderer.js']:
    off = open(f'/tmp/ghd-zh/official-unzip/GitHub Desktop.app/Contents/Resources/app/{fname}', encoding='utf-8').read()
    zh  = open(f'/Volumes/XYH/下载/GithubDesktopZhTool/Mac/{fname}', encoding='utf-8').read()
    i = j = 0
    entries = []
    resyncs = 0
    while i < len(off) and j < len(zh):
        cl = common_prefix_len(off[i:], zh[j:], 262144)
        if cl > 0:
            i += cl; j += cl; continue
        d_off, d_zh = i, j
        bq_o = scan_back_quote(off, d_off); bq_z = scan_back_quote(zh, d_zh)
        pair_ok = False
        if bq_o and bq_z and bq_o[0] == bq_z[0]:
            q, ko = bq_o; kz = bq_z[1]
            if d_off - ko < 400 and d_zh - kz < 400:
                eo = lit_from_start(off, q, ko); ez = lit_from_start(zh, q, kz)
                if eo and ez:
                    lo = off[ko:eo]; lz = zh[kz:ez]
                    po = off[ko-1] if ko > 0 else ''
                    pz = zh[kz-1] if kz > 0 else ''
                    if (not has_han(lo)) and has_han(lz) and po == pz:
                        entries.append((lo, lz, ko))
                        i, j = eo, ez
                        pair_ok = True
        if pair_ok: continue
        # 局部跳窗
        anchor = None
        for w in (48, 32, 24, 16):
            seg = off[i+48:i+48+w]
            if not seg: break
            p = zh.find(seg, j, j + 4000)
            if p >= 0: anchor = (i + 48 + w, p + w); break
        if anchor:
            i, j = anchor; continue
        # 全局重锚
        r = resync(off, zh, i, j)
        if r:
            resyncs += 1
            i, j = r; continue
        print(f'   终止于 off={i} zh={j}')
        break
    print(f'== {fname}: 替换点 {len(entries)}, 重锚 {resyncs} 次')
    m = {}
    for en, cn, pos in entries:
        m.setdefault(en, {"zh": cn, "occ": []})
        m[en]["occ"].append({"pos": pos, "l": off[max(0,pos-56):pos], "r": off[pos+len(en):pos+len(en)+56]})
    all_out[fname] = m

for fname, m in all_out.items():
    off = open(f'/tmp/ghd-zh/official-unzip/GitHub Desktop.app/Contents/Resources/app/{fname}', encoding='utf-8').read()
    for en, v in m.items(): v["total"] = off.count(en)
json.dump(all_out, open('/tmp/ghd-zh/dict9.json','w'), ensure_ascii=False, indent=1)
total_entries = sum(len(m) for m in all_out.values())
total_occ = sum(len(v['occ']) for m in all_out.values() for v in m.values())
print(f'映射条目 {total_entries}, 替换点 {total_occ}')
