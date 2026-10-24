"""Dumps the real body of 加载动画帧_247C (the fact-synced semantics)."""

import re

t = open(r'G:\wof\wt1\wof_cs\src\Cps1Subs.cs', encoding='utf-8', errors='replace').read()
m = re.search(r'(?:public|private|internal|protected)[^\n]*加载动画帧_247C[^\n]*\(', t)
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
body = t[start:i + 1]
open(r'G:\EmuSrc\cps2recomp\work\load_anim.txt', 'w', encoding='utf-8').write(body)
print('%d chars, %d lines' % (len(body), body.count('\n')))
