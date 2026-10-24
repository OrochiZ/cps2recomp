"""Dumps 取得防御值_20D4 — the defense lookup that scales damage."""

import glob
import re

for p in glob.glob(r'G:\wof\wt1\wof_cs\src\**\*.cs', recursive=True):
    t = open(p, encoding='utf-8', errors='replace').read()
    m = re.search(r'(?:public|private|internal|protected)[^\n]*取得防御值_可能对应ASM_20D4\s*\(', t)
    if not m:
        continue
    start = t.rfind('\n', 0, m.start())
    depth, i = 0, t.find('{', m.start())
    while i < len(t):
        if t[i] == '{':
            depth += 1
        elif t[i] == '}':
            depth -= 1
            if depth == 0:
                break
        i += 1
    open(r'G:\EmuSrc\cps2recomp\work\defense.txt', 'w', encoding='utf-8').write(t[start:i + 1])
    print('from %s: %d chars' % (p.split('src')[-1], i + 1 - start))
    break
