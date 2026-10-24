"""How do HurtBoxId/AtkBoxId/BeheldBoxId become rectangles? Dump the collision lookups."""

import re

t = open(r'G:\wof\wt1\wof_cs\src\Cps1Collision.cs', encoding='utf-8', errors='replace').read()
print('Cps1Collision.cs: %d bytes' % len(t))
for key in ('HurtBoxId', 'AtkBoxId', 'BeheldBoxId'):
    idxs = [m.start() for m in re.finditer(key, t)]
    print('\n%s: %d occurrences' % (key, len(idxs)))
    shown = 0
    for i in idxs:
        line_start = t.rfind('\n', 0, i)
        line = t[line_start:t.find('\n', i)].strip()
        if any(op in line for op in ('=', '(', 'Obj.', 'box', 'Box')) and shown < 6:
            print('  ' + line[:120])
            shown += 1

# the box-table base: look for constants added to box ids
for m in re.finditer(r'(0[xX][0-9A-Fa-f]{4,6})[^\n]{0,40}([Bb]ox|框)', t):
    print('const near box: %s' % t[m.start():m.start() + 90].split('\n')[0][:110])
