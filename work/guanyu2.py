"""Follow-ups: who dispatches into 0x1AD4A (the parent chain), Guan Yu's 0x78CE counterpart
in wofch, and the hit-gate routines' identities (with the hex-parse fixed)."""

import csv
import os
import re
import struct
import bisect

work = r'G:\EmuSrc\cps2recomp\work'
ch = open(os.path.join(work, 'wofch_program.bin'), 'rb').read()
jf = open(os.path.join(work, 'wofj', 'program.bin'), 'rb').read()

heads = sorted(int(r[0], 16) for r in
               csv.reader(open(os.path.join(work, 'wofch', 'ghidra_export', 'routines.csv')))
               if r and r[0] != 'routine_address_hex')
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
        names.setdefault(int(r[0], 16), r[8][:44])


def gate(site):
    head = heads[bisect.bisect_right(heads, site) - 1]
    wj = matches.get(head)
    nm = names.get(int(wj[0], 16), '') if wj else ''
    return head, (wj[0] if wj else '-'), (wj[2] if wj else '-'), nm


print('hit-effect gates:')
for site in (0x1844, 0x7710, 0x9DE4, 0x9E10, 0x1AD6A):
    head, wjh, sim, nm = gate(site)
    print('  %06X -> routine %06X -> wofj %s sim %s  %s' % (site, head, wjh, sim, nm))

print('\nlongword references to wofch 0x1AD4A and wofj 0x2159C:')
for tag, mem, val in (('wofch', ch, 0x1AD4A), ('wofj', jf, 0x2159C)):
    needle = struct.pack('>I', val)
    at, hits = 0, []
    while True:
        at = mem.find(needle, at)
        if at < 0:
            break
        hits.append(at)
        at += 1
    print('  %s: %s' % (tag, ', '.join('%06X' % h for h in hits[:8]) or 'none'))

# Guan Yu grabbed: wofj 0x78CE -> wofch counterpart
print('\nwofch counterpart of wofj 0x78CE (关羽_被抓):')
for chh, r in matches.items():
    if r[0] == '00078C' or r[0].upper().endswith('078CE') or int(r[0], 16) == 0x78CE:
        print('  wofch %06X sim %s' % (chh, r[2]))
        i = bisect.bisect_right(heads, chh)
        print('  its routine head: %06X' % heads[i - 1])
