"""Dumps HitboxGet and HITBOX_ROM_BASE, then reads the 9 stand/walk frames' boxes from ROM."""

import re

t = open(r'G:\wof\wt1\wof_cs\src\Cps1Collision.cs', encoding='utf-8', errors='replace').read()
for name in ('HitboxGet', 'HITBOX_ROM_BASE'):
    m = re.search(r'[^\n]*' + name + r'[^\n]*=[^\n]*\n', t)
    if m and 'ROM_BASE' in name:
        print('const: ' + t[m.start():t.find('\n', m.end())].strip()[:120])
        continue
    m = re.search(r'(?:public|private|internal|protected)[^\n]*\b' + name + r'\s*\(', t)
    if m:
        start = t.rfind('\n', 0, m.start())
        depth, i = 0, t.find('{', m.start())
        while i < len(t):
            if t[i] == '{':
                depth += 1
            elif t[i] == '}':
                depth -= 1
                if depth == 0:
                    print(t[start:i + 1])
                    break
            i += 1
