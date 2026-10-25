"""How often does the code before a jump site STATE its own table size?
Looks for range guards (cmpi/andi + bcc) and byte-lookup idioms in the 3 instructions
preceding each of the 1,023 sites."""

import csv
import os
import re

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
work = os.path.join(root, 'work', 'wofj')

order = []
text = {}
for l in open(os.path.join(work, 'program.lst'), errors='replace'):
    m = re.match(r'[ >]([0-9A-F]{6})  (.*)', l.rstrip())
    if m:
        a = int(m.group(1), 16)
        order.append(a)
        text[a] = m.group(2).split(';')[0].strip()
pos = {a: i for i, a in enumerate(order)}

sites = set()
for name in ('jump_tables.csv', 'jump_tables_static.csv', 'jump_tables_weak.csv'):
    for r in csv.reader(open(os.path.join(work, 'ghidra_export', name))):
        if r and r[0] != 'site_hex':
            sites.add(int(r[0], 16))

cmpi = andi = other_guard = byte_lookup = nothing = 0
for s in sorted(sites):
    i = pos.get(s)
    if i is None:
        nothing += 1
        continue
    prev = [text[order[j]] for j in range(max(0, i - 3), i)][::-1]  # nearest first
    found = None
    for p in prev:
        if re.match(r'cmpi\.[bw] #0x([0-9A-F]+),d\d', p):
            found = 'cmpi'
            break
        if re.match(r'andi\.[bw] #0x([0-9A-F]+),d\d', p):
            found = 'andi'
            break
        if re.match(r'(bhi|bcc|bcs|bls)', p):
            found = found or 'branch'
            continue
    if found == 'cmpi':
        cmpi += 1
    elif found == 'andi':
        andi += 1
    elif found == 'branch':
        other_guard += 1
    else:
        nothing += 1
    # the byte-lookup idiom: move.b T(pc,d0.w),d1 right before the jump
    for p in prev[:2]:
        if re.match(r'move\.b \$[0-9A-F]+\(pc,d\d\.w\),d\d', p):
            byte_lookup += 1
            break

print('sites: %d' % len(sites))
print('  cmpi #imm,dX within 3 insns (table size = imm+1): %d' % cmpi)
print('  andi #imm,dX within 3 insns (table size = imm+1, power of 2): %d' % andi)
print('  a branch guard seen but no cmpi/andi: %d' % other_guard)
print('  nothing recognisable: %d' % nothing)
print('  byte-lookup idiom (move.b T(pc,d0.w),d1) near the site: %d' % byte_lookup)
