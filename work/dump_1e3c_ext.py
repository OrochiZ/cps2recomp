"""Dumps SUB_1E3C_外部 (runs right after the walk animation advance)."""

import re

t = open(r'G:\wof\wt1\wof_cs\src\Cps1PlayerLogic.cs', encoding='utf-8', errors='replace').read()
m = re.search(r'(?:public|private|internal|protected)[^\n]*SUB_1E3C_外部\s*\(', t)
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
open(r'G:\EmuSrc\cps2recomp\work\sub1e3c_ext.txt', 'w', encoding='utf-8').write(t[start:i + 1])
print('%d chars' % (i + 1 - start))
