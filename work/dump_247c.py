"""Dumps SUB_247C's definition (the animation-script interpreter) to a UTF-8 file."""

import glob
import re

SRC = r'G:\wof\wt1\wof_cs\src'
out = open(r'G:\EmuSrc\cps2recomp\work\sub247c.txt', 'w', encoding='utf-8')
for p in glob.glob(SRC + r'\**\*.cs', recursive=True):
    t = open(p, encoding='utf-8', errors='replace').read()
    if 'SUB_247C' not in t:
        continue
    m = re.search(r'(?:public|private|internal|protected)[^\n]*SUB_247C[^\n]*\n', t)
    if not m:
        continue
    # walk braces from the definition line to capture the whole method
    start = t.rfind('\n', 0, m.start())
    depth = 0
    i = t.find('{', m.start())
    end = i
    while i < len(t):
        if t[i] == '{':
            depth += 1
        elif t[i] == '}':
            depth -= 1
            if depth == 0:
                end = i + 1
                break
        i += 1
    out.write('=== %s ===\n%s\n' % (p.split('src')[-1], t[start:end]))
    print('dumped from', p.split('src')[-1], 'body chars:', end - start)
out.close()
