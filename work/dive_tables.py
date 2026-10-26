"""Deep dive into the enhanced-mode dispatch tables at 0x1ADCE (normal) vs 0x1ADE2
(enhanced): 5 longword entries each, indexed by 0x20(a0), called via jsr (a1)."""

import csv
import os
import re
import struct
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import m68k  # noqa: E402

ch = open(os.path.join(root, 'work', 'wofch_program.bin'), 'rb').read()

# wofch routine heads, for naming the containing routine and the targets
heads = sorted(int(r[0], 16) for r in
               csv.reader(open(os.path.join(root, 'work', 'wofch', 'ghidra_export', 'routines.csv')))
               if r and r[0] != 'routine_address_hex')
import bisect  # noqa: E402


def routine_of(a):
    i = bisect.bisect_right(heads, a) - 1
    return heads[i] if i >= 0 else 0


matches = {}
for r in csv.reader(open(os.path.join(root, 'work', 'wofch_matches.csv'))):
    if r and len(r) >= 6 and r[0] and r[1] and r[0] != 'wofj_routine':
        try:
            matches[int(r[1], 16)] = (int(r[0], 16), r[2], r[5])
        except ValueError:
            break
names = {}
for r in csv.reader(open(os.path.join(root, 'work', 'wofj', 'ghidra_export', 'csharp_claims.csv'))):
    if r and r[0] != 'address_hex' and r[8]:
        names.setdefault(int(r[0], 16), r[8][:36])


def label(a):
    m = matches.get(routine_of(a))
    nm = names.get(m[0]) if m else None
    return 'wofj %06X sim %s %s' % (m[0], m[1], nm or '') if m else 'routine %06X' % routine_of(a)


container = routine_of(0x1AD6A)
print('the gate 0x1AD6A lives in routine %06X  [%s]' % (container, label(0x1AD6A)))

A = [struct.unpack_from('>I', ch, 0x1ADCE + 4 * i)[0] for i in range(5)]
B = [struct.unpack_from('>I', ch, 0x1ADE2 + 4 * i)[0] for i in range(5)]
print('\nentry |  normal 0x1ADCE | enhanced 0x1ADE2 | same?')
for i, (a, b) in enumerate(zip(A, B)):
    print('  %d   |     %06X     |      %06X      | %s'
          % (i, a, b, '=' if a == b else 'DIFFERENT'))

print('\nper-entry detail:')
for i, (a, b) in enumerate(zip(A, B)):
    for tag, t in (('normal', a), ('enh', b)):
        m = matches.get(routine_of(t))
        nm = names.get(m[0]) if m else None
        print('  [%d %s] %06X  %s' % (i, tag, t, nm or label(t)))
        addr = t
        for n in range(6):
            insn = m68k.decode(ch, addr)
            print('        %06X  %s' % (addr, insn.text[:60]))
            if insn.flow in ('end', 'jump', 'calli', 'branch'):
                break
            addr += insn.length
    if a != b:
        print()

# who calls the containing routine?
print('callers of %06X:' % container)
for l in open(os.path.join(root, 'work', 'wofch', 'program.lst'), errors='replace'):
    m = re.match(r'[ >]([0-9A-F]{6})  (.*)', l.rstrip())
    if m and re.search(r'(jsr|bsr) \$?%06X' % container, m.group(2)):
        print('  %s  %s' % (m.group(1), m.group(2).strip()[:60]))
