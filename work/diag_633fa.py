"""Investigates one address the static analysis missed: 0x633FA in wofj."""

import os
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import m68k  # noqa: E402

work = os.path.join(root, 'work', 'wofj')
mem = open(os.path.join(work, 'program.bin'), 'rb').read()

# the decoded set, from the listing
decoded = set(int(l[1:7], 16) for l in open(os.path.join(work, 'program.lst'))
              if l[:1] in ('>', ' ') and len(l) > 7 and l[1] != ' ')
routines = sorted(set(int(a, 16) for a in (
    l.strip() for l in open(os.path.join(work, 'ghidra_export', 'routines.csv'))) if len(a) == 6))
print('max routine: %06X    0x633FA decoded: %s    0x6324A decoded: %s'
      % (max(routines), 0x633FA in decoded, 0x6324A in decoded))

# the last decoded address at or below 0x633FA, and the first above: the gap it sits in
below = max(a for a in decoded if a <= 0x633FA)
above = min(a for a in decoded if a > 0x633FA)
print('decoded neighbours: %06X ... [%06X, %06X bytes of gap] ... %06X'
      % (below, below, above - below, above))

# does anything reference 0x633FA? absolute longword (tables, lea, jsr)
needle = (0x633FA).to_bytes(4, 'big')
refs = []
at = 0
while True:
    at = mem.find(needle, at)
    if at < 0:
        break
    refs.append(at)
    at += 1
print('longword references to 00633FA at: %s'
      % ', '.join('%06X' % r for r in refs) if refs else 'longword references to 00633FA: none')
for r in refs:
    around = ' '.join('%08X' % int.from_bytes(mem[r - 4 * i:r - 4 * i + 4], 'big') for i in (2, 1))
    nxt = ' '.join('%08X' % int.from_bytes(mem[r + 4 * i:r + 4 * i + 4], 'big') for i in (0, 1, 2))
    print('   context %06X: %s [%s] %s' % (r, around, nxt.split()[0], ' '.join(nxt.split()[1:])))

# and does it decode as a routine? (the same test guess.py applies)
addr = 0x633FA
print('\ndisassembly from 0x633FA:')
for n in range(14):
    insn = m68k.decode(mem, addr)
    tag = '' if addr not in decoded else '   <- already decoded'
    print('  %06X  %-30s%s' % (addr, insn.text, tag))
    if insn.flow in ('end', 'jump', 'calli'):
        break
    if insn.flow in ('branch',):
        break
    addr += insn.length
