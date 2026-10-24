"""Finds and dumps 物理Y_10BC wherever it is defined."""

import glob
import re

for p in glob.glob(r'G:\wof\wt1\wof_cs\src\**\*.cs', recursive=True):
    t = open(p, encoding='utf-8', errors='replace').read()
    m = re.search(r'(?:public|private|internal|protected)[^\n]*void\s+物理Y_10BC\s*\(', t)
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
    open(r'G:\EmuSrc\cps2recomp\work\y10bc.txt', 'w', encoding='utf-8').write(t[start:i + 1])
    print('from %s: %d chars' % (p.split('src')[-1], i + 1 - start))
    break
else:
    print('not found as 物理Y_10BC; searching any definition mentioning 10BC')
    for p in glob.glob(r'G:\wof\wt1\wof_cs\src\**\*.cs', recursive=True):
        t = open(p, encoding='utf-8', errors='replace').read()
        for m in re.finditer(r'(?:public|private)[^\n]*(?:10BC|物理Y)[^\n]*\(', t):
            print('  %s: %s' % (p.split('src')[-1], t[m.start():m.start() + 80].split('\n')[0]))
