"""Where did the 0xE1C00 pocket come from, and is it data?"""

import os
import struct
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import m68k  # noqa: E402

work = os.path.join(root, 'work', 'wofj')
mem = open(os.path.join(work, 'program.bin'), 'rb').read()

# guessed entries above the data gap (0x63248)
guessed = [int(v, 16) for v in open(os.path.join(work, 'guessed.txt')).read().split()[1:]]
above = [g for g in guessed if g >= 0x63248]
print('guessed entries >= 0x63248: %d: %s' % (len(above), ', '.join('%06X' % g for g in sorted(above))))

# what do the bytes at 0xE1C00 look like?
print('\ndisassembly from 0xE1C00:')
addr = 0xE1C00
kinds = {}
for n in range(40):
    insn = m68k.decode(mem, addr)
    kinds[insn.text.split()[0]] = kinds.get(insn.text.split()[0], 0) + 1
    addr += insn.length
print('  first 40 instructions decode as:', dict(sorted(kinds.items(), key=lambda kv: -kv[1])[:6]))

# who points at 0xE1C00? longword references anywhere in the ROM
needle = (0xE1C00).to_bytes(4, 'big')
refs, at = [], 0
while True:
    at = mem.find(needle, at)
    if at < 0:
        break
    refs.append(at)
    at += 1
print('\nlongword references to 00E1C00 at: %s' % (', '.join('%06X' % r for r in refs) or 'none'))
for r in refs:
    row = ' '.join('%08X' % struct.unpack_from('>I', mem, r + 4 * i)[0] for i in range(-2, 3))
    print('  context %06X: %s' % (r, row))

# decoded instructions in the whole pocket, by mnemonic
lines = [l for l in open(os.path.join(work, 'program.lst'), errors='replace')
         if l[:1] in ('>', ' ') and len(l) > 7 and l[1] != ' ']
pocket = [l for l in lines if 0xE1C00 <= int(l[1:7], 16)]
import collections
mn = collections.Counter(l[8:].split()[0] for l in pocket if len(l) > 8)
print('\npocket %d instructions, top mnemonics: %s' % (len(pocket), dict(mn.most_common(5))))
