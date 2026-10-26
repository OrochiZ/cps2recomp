"""Context of the five enhanced-mode gates (tst.b -0x7A96(a5) => RAM FF056A) and their
wofj counterparts, plus what sets the flag to 1 at 0xEDE9E."""

import csv
import os
import re

work = r'G:\EmuSrc\cps2recomp\work'
cl = []
for l in open(os.path.join(work, 'wofch', 'program.lst'), errors='replace'):
    m = re.match(r'([ >])([0-9A-F]{6})  (.*)', l.rstrip())
    if m:
        cl.append((int(m.group(2), 16), m.group(3).strip()))
cidx = {a: i for i, (a, _) in enumerate(cl)}

# routine ownership: nearest preceding block start is a proxy for context naming
matches = {}
for r in csv.reader(open(os.path.join(work, 'wofch_matches.csv'))):
    if r and len(r) >= 6 and r[0] and r[1] and r[0] != 'wofj_routine':
        try:
            matches[int(r[1], 16)] = r
        except ValueError:
            break

names = {}
for r in csv.reader(open(os.path.join(work, 'wofj', 'ghidra_export', 'csharp_claims.csv'))):
    if r and r[0] != 'address_hex' and r[8]:
        names.setdefault(int(r[0], 16), r[8][:34])


def owner_head(a):
    i = cidx[a]
    while i > 0 and cl[i][1][0] != '>':
        i -= 1
    return cl[i][0]


for site in (0x1844, 0x7710, 0x9DE4, 0x9E10, 0x1AD6A, 0xEDE9E, 0xEDF32):
    head = owner_head(site)
    wj = matches.get(head)
    nm = names.get(int(wj[0], 16), '') if wj else ''
    print('=== %06X (routine %06X, wofj %s sim %s %s)' %
          (site, head, wj[0] if wj else '-', wj[2] if wj else '-', nm))
    i = cidx[site]
    for a, t in cl[max(0, i - 4):i + 7]:
        print('   %s %06X  %s' % ('->' if a == site else '  ', a, t[:58]))
