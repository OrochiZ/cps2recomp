"""Why did discovery stop at 0x63248? What's there, and what follows?"""

import os
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import m68k  # noqa: E402

work = os.path.join(root, 'work', 'wofj')
mem = open(os.path.join(work, 'program.bin'), 'rb').read()

# the last decoded instructions up to 0x63248, from the listing
lines = [l.rstrip() for l in open(os.path.join(work, 'program.lst')) if l[:1] in ('>', ' ')]
for l in lines[-14:]:
    print(l)

# and what the bytes after the break decode as
print('\nfrom 0x6324A (the first undecoded even address):')
addr = 0x6324A
for n in range(20):
    insn = m68k.decode(mem, addr)
    print('  %06X  %-8s %s' % (addr, ''.join('%02X' % mem[addr + i] for i in range(min(insn.length, 4))), insn.text))
    if insn.flow in ('end', 'jump', 'calli', 'branch'):
        break
    addr += insn.length
