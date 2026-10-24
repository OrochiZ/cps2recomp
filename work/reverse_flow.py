"""Reverse flow: how many hand-maintained function entries does the static translation miss?"""

import csv

work = r'G:\EmuSrc\cps2recomp\work\wofj'
decoded = set(int(l[1:7], 16) for l in open(work + r'\program.lst', errors='replace')
              if l[:1] in ('>', ' ') and len(l) > 7 and l[1] != ' ')
entries = set()
for line in open(work + r'\entries.txt'):
    line = line.split('#')[0].strip()
    if line:
        entries.add(int(line, 16))

rows = [r for r in csv.reader(open(work + r'\ghidra_export\basepreimp_functions.csv'))
        if r and r[0] != 'entry']
hand = [(int(a, 16)) for a, t in rows if t == '0']
machine = [int(a, 16) for a, t in rows if t == '1']
print('BasePreImp functions: %d total = %d hand (untagged) + %d machine-created'
      % (len(rows), len(hand), len(machine)))

hand_in = [a for a in hand if a in decoded]
hand_out = [a for a in hand if a not in decoded]
print('hand entries inside the static translation: %d (%.0f%%)'
      % (len(hand_in), 100.0 * len(hand_in) / max(1, len(hand))))
print('hand entries the translation does NOT cover: %d' % len(hand_out))
runs = []
for a in sorted(hand_out):
    if runs and a - runs[-1][1] <= 16:
        runs[-1][1] = a
    else:
        runs.append([a, a])
print('  clusters: %d; first ones: %s'
      % (len(runs), ', '.join('%06X' % r[0] for r in sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:10])))
# also: hand entries that ARE decoded but are not routine heads (mid-routine knowledge)
import re
decl = set(int(a, 16) for a in
           re.findall(r'void fn_([0-9A-F]{6})\(', open(work + r'\gen\native_decl.h').read()))
print('hand entries at translated routine heads: %d / %d' % (len([a for a in hand if a in decl]), len(hand_in)))
