"""Guan Yu in the knowledge sources: CODEMAP claims, the identity of the 0x1AD4A
five-slot dispatcher, and the hit-effect gates' routines."""

import csv
import os
import re

work = r'G:\EmuSrc\cps2recomp\work'

print('=== CODEMAP claims mentioning 关羽 ===')
seen = set()
for tag, path in (('wt1', r'G:\wof\wt1\CODEMAP.md'), ('wt2', r'G:\wof\wt2\CODEMAP.md')):
    for line in open(path, encoding='utf-8', errors='replace'):
        if '关羽' in line and line.startswith('|') and line[:4] not in seen:
            seen.add(line[:4])
            print(' ', line.strip()[:120])

print('\n=== names of the actors around the enhanced gate ===')
names = {}
for r in csv.reader(open(os.path.join(work, 'wofj', 'ghidra_export', 'csharp_claims.csv'))):
    if r and r[0] != 'address_hex' and r[8]:
        names.setdefault(int(r[0], 16), r[8][:44])
for a in (0x2159C, 0x1AB08, 0x1BC0A, 0x1CA46):  # wofj counterparts: gate routine + slots 0,1,2
    print('  wofj %06X: %s' % (a, names.get(a, '(no claim)')))

print('\n=== the hit-effect gates: which routines, what claims ===')
wl = [(int(m.group(1), 16), m.group(2).strip())
      for m in (re.match(r'[ >]([0-9A-F]{6})  (.*)', l.rstrip())
                for l in open(os.path.join(work, 'wofch', 'program.lst'), errors='replace')) if m]
widx = {a: i for i, (a, _) in enumerate(wl)}
heads = sorted(int(r[0], 16) for r in
               csv.reader(open(os.path.join(work, 'wofch', 'ghidra_export', 'routines.csv')))
               if r and r[0] != 'routine_address_hex')
import bisect
matches = {}
for r in csv.reader(open(os.path.join(work, 'wofch_matches.csv'))):
    if r and len(r) >= 6 and r[0] and r[1] and r[0] != 'wofj_routine':
        try:
            matches[int(r[1], 16)] = r
        except ValueError:
            break
for site in (0x1844, 0x7710, 0x9DE4, 0x9E10, 0x1AD6A):
    head = heads[bisect.bisect_right(heads, site) - 1]
    wj = matches.get(head)
    nm = names.get(int(wj[0]), '') if wj else ''
    print('  gate %06X: wofch routine %06X -> wofj %s (sim %s) %s'
          % (site, head, wj[0] if wj else '-', wj[2] if wj else '-', nm))
