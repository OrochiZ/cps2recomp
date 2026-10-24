"""Finds SUB_247C's definition loosely and dumps it."""

import glob
import re

SRC = r'G:\wof\wt1\wof_cs\src'
for p in glob.glob(SRC + r'\**\*.cs', recursive=True):
    t = open(p, encoding='utf-8', errors='replace').read()
    for m in re.finditer(r'SUB_247C', t):
        before = t[max(0, m.start() - 120):m.start()]
        if '(' in t[m.end():m.end() + 60] and ('void' in before or 'int' in before.split('(')[-1]):
            start = t.rfind('\n', 0, m.start() - 80)
            start = t.rfind('\n', 0, start) if start > 0 else 0
            chunk = t[start:m.start() + 4500]
            if 'ref OBJ' in chunk[:400] or 'ref Obj' in chunk[:400]:
                print('=== %s ===' % p.split('src')[-1])
                print(chunk)
                raise SystemExit
print('definition not found; call sites only')
