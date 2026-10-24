"""Judges the 215 fed-back seeds: which decode as an instruction at their own address
(real code), which are data ('?'), and how much each kind brought in."""

import os
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import m68k  # noqa: E402

work = os.path.join(root, 'work', 'wofj')
mem = open(os.path.join(work, 'program.bin'), 'rb').read()

# the seeds we just added: the entries file's additions over the previous 4,377 — recover
# them as hand/TX lists again
import csv
decoded_old = None
rows = [r for r in csv.reader(open(os.path.join(work, 'ghidra_export', 'basepreimp_functions.csv')))
        if r and r[0] != 'entry']
# note: basepreimp_functions.csv predates the merge; its 'uncovered' set is still the right list
entries = set()
for line in open(os.path.join(work, 'entries.txt')):
    line = line.split('#')[0].strip()
    if line:
        entries.add(int(line, 16))

import re
lst = open(os.path.join(work, 'program.lst'), errors='replace').read().splitlines()
decoded = set(int(l[1:7], 16) for l in lst if l[:1] in ('>', ' ') and len(l) > 7 and l[1] != ' ')
qmark = set(int(l[1:7], 16) for l in lst if l[:1] in ('>', ' ') and len(l) > 8
            and l[1] != ' ' and l.split()[1] == '?')

hand = sorted(set(int(a, 16) for a, t in rows if t == '0'
                  and not int(a, 16) & 1 and int(a, 16) < 0x100000) & entries
              - set())  # all hand-uncovered currently in entries
tx = sorted(set(int(r[0], 16) for r in csv.reader(open(os.path.join(work, 'ghidra_export', 'csharp_claims.csv')))
                if r and r[0] != 'address_hex' and r[2] == 'TX'
                and not int(r[0], 16) & 1 and int(r[0], 16) < 0x100000) & entries)

for tag, seeds in (('hand', hand), ('TX', tx)):
    good = bad = undec = 0
    bad_list = []
    for a in seeds:
        insn = m68k.decode(mem, a)
        if insn.text == '?':
            bad += 1
            bad_list.append(a)
        else:
            good += 1
    print('%s seeds: %d = %d decode as instructions, %d are data at the seed address'
          % (tag, len(seeds), good, bad))
    if bad_list:
        print('  data seeds: %s' % ', '.join('%06X' % a for a in bad_list[:20]))
