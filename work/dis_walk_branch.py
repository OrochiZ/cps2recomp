"""Disassembles the ROM dir-branch of the standing input (0x1AEE0-0x1AF40)."""

import os
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import m68k  # noqa: E402

mem = open(os.path.join(root, 'work', 'wofj', 'program.bin'), 'rb').read()
addr = 0x1AEE0
while addr < 0x1AF45:
    insn = m68k.decode(mem, addr)
    print('%06X  %-8s %s' % (addr, ''.join('%02X' % mem[addr + i] for i in range(min(insn.length, 6))), insn.text))
    addr += insn.length
