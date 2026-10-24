"""Cross-checks wofj's static translation against the user's emulator recordings.

Reads D:\\Test\\FbaSrc\\bin\\wofj_pc_hit.bit (cumulative executed-PC bitmap, docs/pc_bitmap_coverage.md)
and wofj_edge_hit.edge (PCED records of completed JMP/JSR/BSR edges, runtime-resolved targets),
and reports: what execution reached that the static pass missed (new entries), what was
translated but never executed (dead / over-guessed), and 0x633FA in particular.
"""

import csv
import os
import struct

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
work = os.path.join(root, 'work', 'wofj')
BIN = r'D:\Test\FbaSrc\bin'
LIMIT = 0x100000

# --- the recordings ---
bit = open(os.path.join(BIN, 'wofj_pc_hit.bit'), 'rb').read()
executed = set(pc for pc in range(0, min(LIMIT, len(bit) * 8), 2)
               if (bit[pc >> 3] >> (pc & 7)) & 1)
odd = sum(1 for pc in range(0, min(LIMIT, len(bit) * 8))
          if pc & 1 and (bit[pc >> 3] >> (pc & 7)) & 1)
print('executed PCs: %d (highest %06X; %d odd-address bits, ignored)' % (len(executed), max(executed), odd))

edge = open(os.path.join(BIN, 'wofj_edge_hit.edge'), 'rb').read()
assert edge[:4] == b'PCED', edge[:4]
edges = [(src, tgt, typ) for src, tgt, typ in struct.iter_unpack('<IIB3x', edge[8:])]
names = {1: 'JMP', 2: 'JSR', 3: 'BSR'}
print('edges: %d (%s)' % (len(edges), ', '.join('%d %s' % (sum(1 for e in edges if e[2] == t), n)
                                                 for t, n in names.items())))

# --- the static analysis results ---
decoded = set(int(l[1:7], 16) for l in open(os.path.join(work, 'program.lst'))
              if l[:1] in ('>', ' ') and len(l) > 7 and l[1] != ' ')
blocks = set(int(row[0], 16) for row in csv.reader(open(os.path.join(work, 'ghidra_export', 'blocks.csv')))
             if row and row[0] != 'block_start_hex')
guessed = set(int(v, 16) for v in open(os.path.join(work, 'guessed.txt')).read().split()[1:])

# --- the three-way comparison ---
missed = sorted(executed - blocks)          # execution arrived where no block starts
never = decoded - executed                  # translated but the recordings never ran
print('executed at a block start: %d (%.1f%% of executed)' % (len(executed & blocks), 100 * len(executed & blocks) / len(executed)))
print('executed with NO block start (the real misses): %d' % len(missed))
print('decoded but never executed: %d (%.1f%% of decoded)' % (len(never), 100 * len(never) / len(decoded)))

# misses inside the decoded span = jumps into the middle of existing blocks;
# misses outside it = whole routines never found
in_span = [a for a in missed if a in decoded]
outside = [a for a in missed if a not in decoded]
print('  of the misses: %d land inside decoded code (new block starts), %d in code never decoded' % (len(in_span), len(outside)))

# clusters of never-decoded misses (contiguous runs above 16 bytes apart)
runs = []
for a in outside:
    if runs and a - runs[-1][1] <= 16:
        runs[-1][1] = a
    else:
        runs.append([a, a])
print('  never-decoded clusters: %d, the largest:' % len(runs))
for lo, hi in sorted(runs, key=lambda r: r[0] - r[1])[:8]:
    n = sum(1 for a in outside if lo <= a <= hi)
    print('    %06X-%06X  %d addresses' % (lo, hi, n))

# the user's case
for probe in (0x633FA, 0x6324A):
    print('0x%06X: executed %s, decoded %s, block start %s'
          % (probe, probe in executed, probe in decoded, probe in blocks))

# over-guessing: guessed entries the recordings never reached
g_hit = len(guessed & executed)
print('guessed entries: %d, of which executed: %d, never executed: %d'
      % (len(guessed), g_hit, len(guessed) - g_hit))

# edges: targets with no block start are the same misses seen from the edge side;
# edges whose source is decoded tell us the static picture of the caller
no_target = sorted(set(t for _, t, _ in edges if t not in blocks and t < LIMIT))
print('edge targets without a block start: %d distinct' % len(no_target))

# indirect jumps: our decoded jmp (reg) sites, and what the recordings say they hit
import re
reg_jumps = [int(l[1:7], 16) for l in open(os.path.join(work, 'program.lst'))
             if re.match(r'>?\s*[0-9A-F]{6}  jmp \(a', l)]
indirect = [(s, t) for s, t, typ in edges if s in reg_jumps]
print('decoded jmp (reg) sites: %d; edges leaving them: %d' % (len(reg_jumps), len(indirect)))
