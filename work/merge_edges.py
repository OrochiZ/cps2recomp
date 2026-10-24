"""Merges the recordings' runtime edge targets into entries.txt (the offline --record-entries),
then the next seed_guess + recomp run translates from them too."""

import os
import struct

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
work = os.path.join(root, 'work', 'wofj')
LIMIT = 0x100000

edge = open(r'D:\Test\FbaSrc\bin\wofj_edge_hit.edge', 'rb').read()
assert edge[:4] == b'PCED'
targets = set(t for _, t, _ in struct.iter_unpack('<IIB3x', edge[8:])
              if t < LIMIT and not t & 1)
print('edge targets in ROM: %d' % len(targets))

old = set()
for line in open(os.path.join(work, 'entries.txt')):
    line = line.split('#')[0].strip()
    if line:
        old.add(int(line, 16))
print('entries before: %d -> after merge: %d (+%d)' % (len(old), len(old | targets), len((old | targets) - old)))

with open(os.path.join(work, 'entries.txt'), 'w') as f:
    f.write('# Places the game\'s code was seen to reach in ways the translator cannot follow\n')
    f.write('# (merged from D:\\Test\\FbaSrc\\bin\\wofj_edge_hit.edge: runtime JMP/JSR/BSR targets)\n')
    for e in sorted(old | targets):
        f.write('%06X\n' % e)
