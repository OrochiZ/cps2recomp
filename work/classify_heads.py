"""Classifies wofj's routine heads: static call target (a true 'function') vs entry-derived
container (a place control arrives that no routine claimed). Rewrites routines.csv with the
extra columns, for the Ghidra import's tags."""

import csv
import os
import re
import struct
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import recomp  # noqa: E402

work = os.path.join(root, 'work', 'wofj')
limit = 0x100000
mem = open(os.path.join(work, 'program.bin'), 'rb').read()

entries = [int.from_bytes(mem[4:8], 'big')]
for line in open(os.path.join(work, 'entries.txt')):
    line = line.split('#')[0].strip()
    if line:
        entries.append(int(line, 16))
guessed = [int(v, 16) for v in open(os.path.join(work, 'guessed.txt')).read().split()[1:]]
entries = [e for e in dict.fromkeys(entries + guessed) if e < limit and not e & 1]

_, _, calls = recomp.discover(mem, entries, limit, True)
print('static call targets (jsr/bsr $): %d' % len(calls))

edge = open(r'D:\Test\FbaSrc\bin\wofj_edge_hit.edge', 'rb').read()
dyn_targets = set(t for _, t, typ in struct.iter_unpack('<IIB3x', edge[8:])
                  if typ in (2, 3) and t < limit and not t & 1)   # JSR/BSR only
print('dynamic JSR/BSR targets: %d' % len(dyn_targets))

path = os.path.join(work, 'ghidra_export', 'routines.csv')
rows = [r for r in csv.reader(open(path)) if r and r[0] != 'routine_address_hex']
out = [['routine_address_hex', 'executed', 'call_target', 'dynamic_call_target']]
n_call = n_dyn = 0
for r in rows:
    a = int(r[0], 16)
    is_call = a in calls
    is_dyn = a in dyn_targets
    n_call += is_call
    n_dyn += is_dyn
    out.append([r[0], r[1], 1 if is_call else 0, 1 if is_dyn else 0])
with open(path, 'w', newline='') as f:
    csv.writer(f).writerows(out)

print('routine heads: %d  static call targets: %d (%.0f%%)  dynamic call targets: %d (%.0f%%)'
      % (len(rows), n_call, 100.0 * n_call / len(rows), n_dyn, 100.0 * n_dyn / len(rows)))
print('containers (no call site at all): %d' % (len(rows) - n_call))
