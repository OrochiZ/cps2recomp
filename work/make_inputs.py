#!/usr/bin/env python3
"""Recreates what the port's --dump-program writes, without building the port (CPS-1 games):

  work/<id>/program.bin          the 68000 program: the program ROMs, each 16-bit word
                                 byte-swapped (they hold words low byte first), concatenated
                                 in the order they sit on the board (romset.cpp; a CPS-1's
                                 program is not enciphered, and .data is the same bytes)
  work/<id>/program.bin.z80      the sound program's fixed part (first 0x8000 bytes) as data
                                 reads see it (the Kabuki cipher's data view)
  work/<id>/program.bin.z80ops   ... and as opcode reads see it
  work/<id>/entries.txt          the interrupt handlers from the vector table (what the port's
                                 --record-entries notes on its first run)

Usage: python work/make_inputs.py [dino|wof|wofj]

Per-game data (all from MAME): the maincpu ROM_LOAD16_WORD_SWAP list of ROM_START gives the
program files' order, and kabuki.cpp's <game>_decode gives the sound key. A clone set differs
from its parent only in the program ROMs: the sound ROM and the Kabuki key are the family's
(the wof family all runs init_wof). The Kabuki deciphering itself is machine/kabuki.cpp's,
cross-checked against MAME's on every byte, and the result is checked against the known
plaintext every CPS-1 QSound sound program starts with.
"""

import os
import sys
import zipfile
import zlib

GAMES = {
    # dino: Cadillacs and Dinosaurs (World 930201)
    'dino': dict(
        zip=r'G:\Game\Mame32\roms\dino.zip',
        # ROM_START( dino ): cde_23a.8f @0x000000, cde_22a.7f @0x080000, cde_21a.6f @0x100000
        program=[0x8f4e585e, 0x9278aa12, 0x66d23de2],
        sound=0x605fdb0b,  # cd_q.5k
        limit=0x180000,
        kabuki=(0x76543210, 0x24601357, 0x4343, 0x43),  # kabuki.cpp: dino_decode
    ),
    # wof: Warriors of Fate (World 921031)
    'wof': dict(
        zip=r'G:\Game\Mame32\roms\wof.zip',
        # ROM_START( wof ): tk2e_23c.8f @0x000000, tk2e_22c.7f @0x080000
        program=[0x0d708505, 0x608c17e3],
        sound=0xc9183a0d,  # tk2_qa.5k
        limit=0x100000,
        kabuki=(0x01234567, 0x54163072, 0x5151, 0x51),  # kabuki.cpp: wof_decode
    ),
    # wofj: Tenchi wo Kurau II (Japan 921031), a clone of wof
    'wofj': dict(
        zip=r'G:\Game\Mame32\roms\wof.zip',  # the merged set holds the Japan files too
        # ROM_START( wofj ): tk2j_23c.8f @0x000000, tk2j_22c.7f @0x080000 (tk2j23c/tk2j22c.bin)
        program=[0x9b215a68, 0xb74b09ac],
        sound=0xc9183a0d,  # tk2_qa.5k: the family's sound driver
        limit=0x100000,
        kabuki=(0x01234567, 0x54163072, 0x5151, 0x51),  # the whole wof family runs init_wof
    ),
}

game = sys.argv[1] if len(sys.argv) > 1 else 'dino'
if game not in GAMES:
    raise SystemExit('usage: make_inputs.py [%s]' % '|'.join(GAMES))
cfg = GAMES[game]

WORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), game)
os.makedirs(WORK, exist_ok=True)

bycrc = {}
with zipfile.ZipFile(cfg['zip']) as z:
    for info in z.infolist():
        data = z.read(info)
        crc = zlib.crc32(data) & 0xffffffff
        bycrc.setdefault(crc, data)
        print('%-14s %8d  crc %08X' % (info.filename, len(data), crc))

need = cfg['program'] + [cfg['sound']]
missing = ['%08X' % c for c in need if c not in bycrc]
if missing:
    raise SystemExit('not this ROM set (missing or different by CRC: %s)' % missing)

# --- program.bin: the program ROMs, each 16-bit word byte-swapped (romset.cpp) ---
def swap16(data):
    out = bytearray(len(data))
    out[0::2] = data[1::2]
    out[1::2] = data[0::2]
    return bytes(out)

program = b''.join(swap16(bycrc[c]) for c in cfg['program'])
assert len(program) == cfg['limit'], (len(program), cfg['limit'])
open(os.path.join(WORK, 'program.bin'), 'wb').write(program)
open(os.path.join(WORK, 'program.bin.data'), 'wb').write(program)  # a CPS-1's data view is the same

# --- Kabuki: machine/kabuki.cpp's decipher; the key is MAME's <game>_decode ---
SWAP1, SWAP2, ADDR, XOR = cfg['kabuki']

def swap_pairs(x, pairs):
    mask = ((0x03 if pairs & 1 else 0) | (0x0C if pairs & 2 else 0) |
            (0x30 if pairs & 4 else 0) | (0xC0 if pairs & 8 else 0))
    swapped = ((x & 0x55) << 1 | (x & 0xAA) >> 1) & 0xff
    return (x & ~mask & 0xff) | (swapped & mask)

def rot(x):      return ((x << 1) | (x >> 7)) & 0xff
def rot_back(x): return ((x >> 1) | (x << 7)) & 0xff

def nib(key, n): return (key >> (4 * n)) & 7

def pairs_forward(key, first, select):
    return sum(((select >> nib(key, first + j)) & 1) << j for j in range(4))

def pairs_backward(key, first, select):
    return sum(((select >> nib(key, first + 3 - j)) & 1) << j for j in range(4))

def low_steps(x, a, b):  return swap_pairs(rot(swap_pairs(x, a)), b)
def high_steps(x, a, b): return swap_pairs(rot(swap_pairs(rot(x), a)), b)

def decipher(byte, select):
    low, high = select & 0xff, select >> 8
    mid = low_steps(byte, pairs_forward(SWAP1, 0, low), pairs_backward(SWAP1, 4, low))
    return high_steps(mid ^ XOR, pairs_backward(SWAP2, 0, high), pairs_forward(SWAP2, 4, high))

# MAME's own bytedecode (src/mame/capcom/kabuki.cpp), to cross-check every byte
def bitswap1(src, key, select):
    if select & (1 << ((key >> 0) & 7)): src = (src & 0xfc) | ((src & 0x01) << 1) | ((src & 0x02) >> 1)
    if select & (1 << ((key >> 4) & 7)): src = (src & 0xf3) | ((src & 0x04) << 1) | ((src & 0x08) >> 1)
    if select & (1 << ((key >> 8) & 7)): src = (src & 0xcf) | ((src & 0x10) << 1) | ((src & 0x20) >> 1)
    if select & (1 << ((key >> 12) & 7)): src = (src & 0x3f) | ((src & 0x40) << 1) | ((src & 0x80) >> 1)
    return src & 0xff

def bitswap2(src, key, select):
    if select & (1 << ((key >> 12) & 7)): src = (src & 0xfc) | ((src & 0x01) << 1) | ((src & 0x02) >> 1)
    if select & (1 << ((key >> 8) & 7)): src = (src & 0xf3) | ((src & 0x04) << 1) | ((src & 0x08) >> 1)
    if select & (1 << ((key >> 4) & 7)): src = (src & 0xcf) | ((src & 0x10) << 1) | ((src & 0x20) >> 1)
    if select & (1 << ((key >> 0) & 7)): src = (src & 0x3f) | ((src & 0x40) << 1) | ((src & 0x80) >> 1)
    return src & 0xff

def mame_bytedecode(src, select):
    src = bitswap1(src, SWAP1 & 0xffff, select & 0xff)
    src = ((src & 0x7f) << 1) | ((src & 0x80) >> 7)
    src = bitswap2(src, SWAP1 >> 16, select & 0xff)
    src ^= XOR
    src = ((src & 0x7f) << 1) | ((src & 0x80) >> 7)
    src = bitswap2(src, SWAP2 & 0xffff, select >> 8)
    src = ((src & 0x7f) << 1) | ((src & 0x80) >> 7)
    src = bitswap1(src, SWAP2 >> 16, select >> 8)
    return src & 0xff

rom = bycrc[cfg['sound']][:0x8000]
ops = bytes(decipher(rom[a], (a + ADDR) & 0xffff) for a in range(0x8000))
data = bytes(decipher(rom[a], ((a ^ 0x1FC0) + ADDR + 1) & 0xffff) for a in range(0x8000))
for a in range(0x8000):  # the two implementations must agree everywhere
    assert ops[a] == mame_bytedecode(rom[a], (a + ADDR) & 0xffff), a
    assert data[a] == mame_bytedecode(rom[a], ((a ^ 0x1FC0) + ADDR + 1) & 0xffff), a

# How Capcom's QSound sound programs start (kabuki.cpp's 'cleared' form). op: a byte the Z80
# reads as an instruction (the opcode view); arg: one it reads as an operand (the data view)
op_known = {0x00: 0xF3, 0x01: 0xED, 0x02: 0x56, 0x03: 0x31, 0x06: 0x21, 0x09: 0x11,
            0x0C: 0x01, 0x0F: 0x36, 0x11: 0xED, 0x12: 0xB0, 0x13: 0x3E, 0x15: 0x32,
            0x18: 0xC3, 0x38: 0xF3, 0x39: 0x08, 0x3A: 0xD9}
arg_known = {0x04: 0xFF, 0x05: 0xFF, 0x07: 0x00, 0x08: 0xF0, 0x0A: 0x01, 0x0B: 0xF0,
             0x0D: 0xFF, 0x0E: 0x0F, 0x10: 0x00, 0x14: 0x77, 0x16: 0xFF, 0x17: 0xCF}
bad = {('op', a): (ops[a], v) for a, v in op_known.items() if ops[a] != v}
bad.update({('arg', a): (data[a], v) for a, v in arg_known.items() if data[a] != v})
if bad:
    raise SystemExit('the deciphered start does not read as a QSound program: %s' % bad)

open(os.path.join(WORK, 'program.bin.z80'), 'wb').write(data)    # as data reads see it
open(os.path.join(WORK, 'program.bin.z80ops'), 'wb').write(ops)  # as opcode reads see it
print('z80: reset jumps to %04X' % (data[0x19] | data[0x1A] << 8))

# --- entries.txt: the interrupt handlers (autovectors L1-L7), as the port records them ---
reset = int.from_bytes(program[4:8], 'big')
print('68000 reset PC = %06X' % reset)
entries = set()
for v in range(25, 32):  # 0x64..0x7C
    t = int.from_bytes(program[v * 4:v * 4 + 4], 'big')
    print('  vector %02X (level %d): %06X' % (v * 4, v - 24, t))
    if t and not t & 1 and t < cfg['limit']:
        entries.add(t)
with open(os.path.join(WORK, 'entries.txt'), 'w') as f:
    f.write('# Places the game\'s code was seen to reach in ways the translator cannot follow\n')
    for e in sorted(entries):
        f.write('%06X\n' % e)
print('entries.txt: %d interrupt handler(s)' % len(entries))
print('wrote program.bin, program.bin.data, program.bin.z80, program.bin.z80ops, entries.txt')
