"""Dumps 取得记录长度_10744 — the record length formula."""

import re

t = open(r'G:\wof\wt1\wof_cs\src\Cps1LevelScript.cs', encoding='utf-8', errors='replace').read()
m = re.search(r'(?:public|private|internal|protected)[^\n]*取得记录长度[^\n]*\(', t)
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
print(t[start:i + 1])
