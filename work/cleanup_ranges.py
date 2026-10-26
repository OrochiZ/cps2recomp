"""Builds the cleanup ranges for wofch: (a) the content ranges of every registered jump
table (those bytes are data by construction), (b) byte-lookup tables referenced by
'move.b $X(pc,dN.w)' (the 0x1ADA6 class), walked only over addresses that are decoded,
unreferenced, and not call targets -- so real code is never cleared."""

import csv
import os
import re

work = r'G:\EmuSrc\cps2recomp\work'
ch = open(work + r'\wofch_program.bin', 'rb').read()
LIMIT = 0x100000

decoded = []
text = {}
for l in open(work + r'\wofch\program.lst', errors='replace'):
    m = re.match(r'[ >]([0-9A-F]{6})  (.*)', l.rstrip())
    if m:
        a = int(m.group(1), 16)
        decoded.append(a)
        text[a] = m.group(2).split(';')[0].strip()
decoded = set(decoded)

blob = ' '.join(text.values())
protected = set()          # control-flow targets and table targets: never clear these
for a, t in text.items():
    if re.match(r'(jmp|jsr|bra|bsr|dbra|dbf)', t) or re.match(r'b(cc|cs|eq|ne|ge|gt|hi|le|lt|ls|mi|ne|pl|vc|vs|t|f)', t):
        for v in re.findall(r'\$([0-9A-F]+)', t):
            protected.add(int(v, 16))
for r in csv.reader(open(os.path.join(work, 'wofch', 'ghidra_export', 'routines.csv'))):
    if r and r[0] != 'routine_address_hex' and r[2] == '1':
        protected.add(int(r[0], 16))  # static call targets
for name in ('jump_tables_static.csv', 'jump_tables_weak.csv', 'jump_tables_passE.csv',
             'jump_tables_rawfix.csv'):
    for r in csv.reader(open(os.path.join(work, 'wofch', 'ghidra_export', name))):
        if r and r[0] != 'site_hex':
            protected.add(int(r[0], 16))

ranges = []
# (a) jump-table content
for name in ('jump_tables_static.csv', 'jump_tables_weak.csv', 'jump_tables_passE.csv',
             'jump_tables_rawfix.csv'):
    for r in csv.reader(open(os.path.join(work, 'wofch', 'ghidra_export', name))):
        if r and r[0] != 'site_hex':
            base, kind, n = int(r[1], 16), int(r[2]), int(r[3])
            ranges.append((base, base + n * (4 if kind else 2)))

# (b) byte-lookup tables
n_byte = 0
for a in sorted(text):
    m = re.match(r'move\.b \$([0-9A-F]+)\(pc,d\d\.w\)', text[a])
    if not m:
        continue
    x = int(m.group(1), 16)
    if not 0x400 <= x < LIMIT:
        continue
    end = x
    while end < min(x + 512, LIMIT) and end in decoded and end not in protected:
        end += 1
    if end > x:
        ranges.append((x, end))
        n_byte += 1

# merge and keep table targets out of the cleared area: shrink ranges that would cover a
# protected address (split around it)
merged = []
for lo, hi in sorted(ranges):
    if merged and lo <= merged[-1][1]:
        merged[-1][1] = max(merged[-1][1], hi)
    else:
        merged.append([lo, hi])
final = []
for lo, hi in merged:
    cur = lo
    for p in sorted(p for p in protected if lo <= p < hi):
        if p > cur:
            final.append((cur, p))
        cur = p + 2
    if cur < hi:
        final.append((cur, hi))

with open(os.path.join(work, 'wofch', 'ghidra_export', 'cleanup_ranges.csv'), 'w',
          newline='') as f:
    w = csv.writer(f)
    w.writerow(['from_hex', 'to_hex'])
    w.writerows([['%06X' % lo, '%06X' % hi] for lo, hi in final])
print('table-content ranges: %d, byte tables: %d; after merge/protection: %d ranges, '
      '%d bytes' % (len(ranges), n_byte, len(final), sum(hi - lo for lo, hi in final)))
print('0x1ADA6 covered:', any(lo <= 0x1ADA6 < hi for lo, hi in final))
