"""Finds the handler tables guess.py lives on, in wofj's program, and cross-checks them with
the entries the seeded guess actually produced."""

import os

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
mem = open(os.path.join(root, 'work', 'wofj', 'program.bin'), 'rb').read()
guessed = set(int(l, 16) for l in open(os.path.join(root, 'work', 'wofj', 'guessed.txt'))
              .read().split()[1:])

# runs of longwords that look like code pointers: even, inside the program, not tiny
best = []
at = 0x400
while at < len(mem) - 4:
    run = []
    while at < len(mem) - 4:
        v = int.from_bytes(mem[at:at + 4], 'big')
        if v & 1 or v < 0x100 or v >= len(mem):
            break
        run.append(v)
        at += 4
    if len(run) >= 6:
        best.append((len(run), run))
    at += 4

best.sort(reverse=True)
total = sum(n for n, _ in best)
print('%d pointer-table runs (>=6 entries) holding %d pointers; the four longest:' % (len(best), total))
for n, run in best[:4]:
    start = mem.find(run[0].to_bytes(4, 'big'))
    hits = sum(1 for v in run if v in guessed)
    print('  %2d pointers: %s ... %s   (%d of them in the seeded guesses)'
          % (n, ', '.join('%06X' % v for v in run[:5]), '%06X' % run[-1], hits))

# one routine such a table points at, as it disassembles
import sys
sys.path.insert(0, os.path.join(root, 'tools'))
import m68k  # noqa: E402

target = best[0][1][0]
print('\nfirst target %06X disassembles as:' % target)
addr = target
for _ in range(8):
    insn = m68k.decode(mem, addr)
    print('  %06X  %s' % (addr, insn.text))
    if insn.flow in ('end', 'jump', 'calli', 'branch'):
        break
    if insn.flow == 'call':
        addr = insn.target
        continue
    addr += insn.length
