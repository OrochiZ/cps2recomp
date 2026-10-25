"""Dumps 处理记录_10708 — the script record walker with the type→length mapping."""

import re

t = open(r'G:\wof\wt1\wof_cs\src\Cps1LevelScript.cs', encoding='utf-8', errors='replace').read()
m = re.search(r'(?:public|private|internal|protected)[^\n]*处理记录_可能对应ASM_10708\s*\(', t)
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
open(r'G:\EmuSrc\cps2recomp\work\record_walker.txt', 'w', encoding='utf-8').write(t[start:i + 1])
print('%d chars' % (i + 1 - start))
# also any length-table constants in the file
for mm in re.finditer(r'[^\n]*(?:长度|记录长|Length)[^\n]*=[^\n]*\n', t):
    s = mm.group(0).strip()
    if '0x' in s:
        print('const:', s[:130])
