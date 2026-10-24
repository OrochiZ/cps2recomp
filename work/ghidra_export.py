"""Exports wofj's statically discovered layout as lead lists for a Ghidra project.

Writes work/wofj/ghidra_export/:
  routines.csv        every routine head recomp.py made a function of (call targets, entries,
                      guesses that held) -- the game's function layout, as far as static
                      analysis + seeded guessing found it
  blocks.csv          every block start (places control can arrive at) with its routine
  code_covered.csv    every decoded instruction address (chain-validated by the translator)
  pointer_tables.csv  runs of code pointers in the ROM -- the game's own dispatch tables, each
                      target tried as a routine from scratch (validated 1/0)
"""

import csv
import os
import re
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import guess as guesser  # noqa: E402

game = 'wofj'
work = os.path.join(root, 'work', game)
gen = os.path.join(work, 'gen')
out = os.path.join(work, 'ghidra_export')
os.makedirs(out, exist_ok=True)
limit = 0x100000

# routines: the fn_XXXXXX declarations
routines = sorted(set(int(a, 16) for a in
                      re.findall(r'void fn_([0-9A-F]{6})\(', open(os.path.join(gen, 'native_decl.h')).read())))

# the recordings: a PC is executed if its bit is set in the bitmap (docs/pc_bitmap_coverage.md)
bit = open(r'D:\Test\FbaSrc\bin\wofj_pc_hit.bit', 'rb').read()
def ran(a):
    return a >> 3 < len(bit) and (bit[a >> 3] >> (a & 7)) & 1

with open(os.path.join(out, 'routines.csv'), 'w', newline='') as f:
    csv.writer(f).writerows([['routine_address_hex', 'executed']] +
                            [['%06X' % r, 1 if ran(r) else 0] for r in routines])

# blocks: kEntries pairs (block start, its routine)
table = open(os.path.join(gen, 'native_table.cpp')).read()
pairs = re.findall(r'\{0x([0-9A-F]+), fn_([0-9A-F]{6})\}', table)
with open(os.path.join(out, 'blocks.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['block_start_hex', 'routine_hex'])
    for start, routine in sorted(set(pairs), key=lambda p: int(p[0], 16)):
        w.writerow([start, routine])

# every decoded instruction address, from the disassembly listing (lines starting with '>' or ' ')
code = sorted(int(l[1:7], 16) for l in open(os.path.join(work, 'program.lst'))
              if l[:1] in ('>', ' ') and len(l) > 7 and l[1] != ' ')
with open(os.path.join(out, 'code_covered.csv'), 'w', newline='') as f:
    csv.writer(f).writerows([['instruction_address_hex', 'executed']] +
                            [['%06X' % a, 1 if ran(a) else 0] for a in code])

# the guesses, and what became of them: executed by the recordings / in the final translation
guessed = sorted(int(v, 16) for v in open(os.path.join(work, 'guessed.txt')).read().split()[1:])
with open(os.path.join(out, 'guesses.csv'), 'w', newline='') as f:
    csv.writer(f).writerows([['guessed_address_hex', 'executed', 'in_final_translation']] +
                            [['%06X' % g, 1 if ran(g) else 0, 1 if g in code else 0] for g in guessed])

# pointer tables in the ROM, each target validated by decoding from scratch
mem = open(os.path.join(work, 'program.bin'), 'rb').read()
data = open(os.path.join(work, 'program.bin.data'), 'rb').read()
g = guesser.Guesser(mem, data, {}, 0x400, limit)
with open(os.path.join(out, 'pointer_tables.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['table_address_hex', 'entry_index', 'target_hex', 'decodes_as_routine'])
    at = 0x400
    while at < len(mem) - 4:
        run = []
        while at < len(mem) - 4:
            v = int.from_bytes(mem[at:at + 4], 'big')
            if v & 1 or v < 0x100 or v >= limit:
                break
            run.append(v)
            at += 4
        if len(run) >= 4:
            base = at - 4 * len(run)
            for i, v in enumerate(run):
                w.writerow(['%06X' % base, i, '%06X' % v, 1 if g.trial(v) is not None else 0])
        at += 4

print('routines: %d   blocks: %d   decoded instructions: %d' % (len(routines), len(set(pairs)), len(code)))
print('wrote %s' % out)
