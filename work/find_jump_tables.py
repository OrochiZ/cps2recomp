"""Finds the jump table for every recorded jump site: for each site's runtime targets,
scan the ROM for the longest run of entries mapping onto them (word offsets from the base,
or absolute longword pointers). Writes jump_tables.csv for the Ghidra script."""

import csv
import struct
import urllib.request
import json

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
LIMIT = 0x100000

edge = open(r'D:\Test\FbaSrc\bin\wofj_edge_hit.edge', 'rb').read()
jumps = {}
for src, tgt, typ in struct.iter_unpack('<IIB3x', edge[8:]):
    if typ != 1:  # JMP only
        continue
    jumps.setdefault(src, set()).add(tgt)

rows = []
for src, targets in sorted(jumps.items()):
    targets = {t for t in targets if t < LIMIT}
    if len(targets) < 2 or not 0 <= src < LIMIT:
        continue
    if src not in targets and not any(True for _ in ()):  # no-op guard
        pass
    best = (0, 0, 0)  # run length, base, kind (0 word-offsets, 1 longs)
    for b in range(0x400, LIMIT - 4, 2):
        for kind, step in ((0, 2), (1, 4)):
            if kind == 1 and b & 3:
                continue
            t0 = (struct.unpack_from('>I', mem, b)[0] if kind
                  else b + struct.unpack_from('>h', mem, b)[0])
            if t0 not in targets:
                continue
            run, a = 0, b
            while a + step <= LIMIT:
                t = (struct.unpack_from('>I', mem, a)[0] if kind
                     else b + struct.unpack_from('>h', mem, a)[0])
                if t not in targets:
                    break
                run += 1
                a += step
            if run > best[0]:
                best = (run, b, kind)
    if best[0] >= 2:
        rows.append([src, best[1], best[2], best[0], len(targets)])

with open(r'G:\EmuSrc\cps2recomp\work\wofj\ghidra_export\jump_tables.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['site_hex', 'base_hex', 'kind', 'entries_matched', 'targets_recorded'])
    w.writerows([['%06X' % r[0], '%06X' % r[1], r[2], r[3], r[4]] for r in rows])

print('jump sites with 2+ targets: %d; tables located: %d'
      % (sum(1 for t in jumps.values() if len(t) >= 2), len(rows)))
for r in rows:
    print('  site %06X -> table %06X %s (%d/%d targets matched)'
          % (r[0], r[1], 'longs' if r[2] else 'words', r[3], r[4]))
