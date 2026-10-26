"""Cleanest convention test: sites present in BOTH the edge-derived tables (empirical
base, from runtime targets) and the decoder-based static tables -- compare the bases."""

import csv
import os
import struct

work = r'G:\EmuSrc\cps2recomp\work'

edge = {}
for r in csv.reader(open(os.path.join(work, 'wofj', 'ghidra_export', 'jump_tables.csv'))):
    if r and r[0] != 'site_hex':
        edge[int(r[0], 16)] = int(r[1], 16)
stat = {}
for r in csv.reader(open(os.path.join(work, 'wofj', 'ghidra_export', 'jump_tables_static.csv'))):
    if r and r[0] != 'site_hex':
        stat[int(r[0], 16)] = int(r[1], 16)

both = set(edge) & set(stat)
same = sum(1 for s in both if edge[s] == stat[s])
off2 = sum(1 for s in both if abs(edge[s] - stat[s]) == 2)
other = [(s, stat[s], edge[s]) for s in both if abs(edge[s] - stat[s]) not in (0, 2)]
print('sites in both edge-derived and static: %d' % len(both))
print('bases identical: %d' % same)
print('bases differ by exactly 2: %d' % off2)
print('other differences: %d' % len(other))
for s, st, e in other[:8]:
    print('  site %06X: static %06X vs edge %06X' % (s, st, e))

# and for the +2 cases, which one is right? compare with runtime reachability
jf = open(os.path.join(work, 'wofj', 'program.bin'), 'rb').read()
data = open(r'D:\Test\FbaSrc\bin\wofj_edge_hit.edge', 'rb').read()
edges = {}
for src, tgt, typ in struct.iter_unpack('<IIB3x', data[8:]):
    if typ == 1:
        edges.setdefault(src, set()).add(tgt)


def sext16(w):
    return w - 0x10000 if w >= 0x8000 else w


def reaches(base, targets, n=256):
    for t in targets:
        if not any(base + sext16(struct.unpack_from('>H', jf, base + 2 * i)[0]) == t
                   for i in range(n) if base + 2 * i + 2 <= 0x100000):
            return False
    return True


for s in both:
    if edge[s] != stat[s] and abs(edge[s] - stat[s]) == 2:
        t = edges.get(s, set())
        print('site %06X: static %06X reaches-runtime=%s | edge %06X reaches-runtime=%s'
              % (s, stat[s], reaches(stat[s], t), edge[s], reaches(edge[s], t)))
