#!/usr/bin/env python3
# apply.py v3 (最终版): occ精确指纹替换
import json, sys, subprocess, tempfile, os, shutil

def apply_one(src, mappings):
    out = src
    stat = dict(total=len(mappings), present=0, replaced=0, fp=0, uniq=0, miss=0)
    for en, m in mappings.items():
        if en not in out: continue
        stat['present'] += 1
        occ = []
        i = 0
        while True:
            i = out.find(en, i)
            if i < 0: break
            occ.append(i); i += len(en)
        hits = []
        for oq in occ:
            cl = out[max(0, oq-56):oq]; cr = out[oq+len(en):oq+len(en)+56]
            for fp in m['occ']:
                if fp['l'] == cl or fp['r'] == cr:
                    hits.append(oq); break
                # 版本漂移容忍: 尾部/头部24字节
                if (len(fp['l']) >= 24 and cl.endswith(fp['l'][-24:])) or (len(fp['r']) >= 24 and cr[:24] == fp['r'][:24]):
                    hits.append(oq); break
        if hits:
            for oq in sorted(set(hits), reverse=True):
                out = out[:oq] + m['zh'] + out[oq+len(en):]
            stat['fp'] += 1; stat['replaced'] += len(set(hits))
        elif len(en) >= 16 and len(occ) == 1:
            out = out.replace(en, m['zh'])
            stat['uniq'] += 1; stat['replaced'] += 1
        else:
            stat['miss'] += 1
    return out, stat

def main():
    main_path, rend_path, dict_path = sys.argv[1], sys.argv[2], sys.argv[3]
    d = json.load(open(dict_path))
    tmpdir = tempfile.mkdtemp()
    try:
        results = {}
        for fname, path in [('main.js', main_path), ('renderer.js', rend_path)]:
            src = open(path, encoding='utf-8').read()
            out, stat = apply_one(src, d[fname])
            tmp = os.path.join(tmpdir, fname)
            open(tmp, 'w', encoding='utf-8').write(out)
            r = subprocess.run(['node', '--check', tmp], capture_output=True, text=True)
            if r.returncode != 0:
                print(f'❌ {fname} 语法校验失败, 已中止(原文件未动): {r.stderr[:200]}')
                sys.exit(1)
            results[fname] = stat
        for fname, path in [('main.js', main_path), ('renderer.js', rend_path)]:
            shutil.copy(os.path.join(tmpdir, fname), path)
        for fname, st in results.items():
            print(f'{fname}: 映射{st["total"]} 存在{st["present"]} 替换{st["replaced"]} (指纹{st["fp"]}/唯一{st["uniq"]}) 未匹配{st["miss"]}')
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

if __name__ == '__main__':
    main()
