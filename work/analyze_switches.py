"""Answers three questions about wofch vs wofj in one pass:
  - saves wofch's disassembly listing (from the same discovery pipeline);
  - tail-region accounting: filler (0xFF/0x00 runs) vs code, both programs;
  - every reference to the enhanced-version switch (ROM 0xED947, RAM 0xFF056A) with
    instruction context, its routine, and the routine's wofj counterpart.
"""

import csv
import os
import re
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import guess as guesser  # noqa: E402
import recomp  # noqa: E402

LIMIT = 0x100000
TAIL = 0x63248

jf = open(os.path.join(root, 'work', 'wofj', 'program.bin'), 'rb').read()
ch = open(os.path.join(root, 'work', 'wofch_program.bin'), 'rb').read()


def discover(mem):
    entries = [int.from_bytes(mem[4:8], 'big')]
    for v in range(25, 32):
        t = int.from_bytes(mem[v * 4:v * 4 + 4], 'big')
        if t and not t & 1 and t < LIMIT:
            entries.append(t)
    entries = [e for e in dict.fromkeys(entries) if e < LIMIT and not e & 1]
    insns, starts, calls = recomp.discover(mem, entries, LIMIT, True)
    guessed = guesser.guess(mem, mem, insns, 0x400, LIMIT)
    insns, starts, calls = recomp.discover(mem, entries + guessed, LIMIT, True)
    blocks = recomp.make_blocks(insns, starts)
    first = [entries[0]] + sorted(calls - {entries[0]})
    routines = recomp.make_routines(blocks, first,
                                    [e for e in entries + guessed if e not in calls] + sorted(starts))
    owner = {}
    for head, members in routines:
        for blk in members:
            for insn in blocks[blk].insns:
                owner[insn.addr] = head
    return insns, owner


ci, cowner = discover(ch)
os.makedirs(os.path.join(root, 'work', 'wofch'), exist_ok=True)
with open(os.path.join(root, 'work', 'wofch', 'program.lst'), 'w') as f:
    for addr in sorted(ci):
        f.write('%s%06X  %s\n' % ('>' if addr in cowner else ' ', addr, ci[addr].text))
print('wofch: %d instructions, listing saved' % len(ci))

# --- tail accounting -------------------------------------------------------
def filler(mem, lo, hi, byte):
    run = best = 0
    for i in range(lo, hi):
        if mem[i] == byte:
            run += 1
            best = max(best, run)
        else:
            run = 0
    # percentage in runs >= 32
    n = cur = 0
    for i in range(lo, hi):
        if mem[i] == byte:
            cur += 1
        else:
            if cur >= 32:
                n += cur
            cur = 0
    if cur >= 32:
        n += cur
    return n, best


ji = set(int(l[1:7], 16) for l in open(os.path.join(root, 'work', 'wofj', 'program.lst'),
                                       errors='replace')
         if l[:1] in ('>', ' ') and len(l) > 7 and l[1] != ' ')
for name, mem, ins in (('wofj', jf, ji), ('wofch', ch, set(ci))):
    ff, ffmax = filler(mem, TAIL, LIMIT, 0xFF)
    zz, zzmax = filler(mem, TAIL, LIMIT, 0x00)
    above = sum(1 for a in ins if a >= TAIL)
    print('%s tail %06X-%06X: code insns %d | 0xFF-run bytes %d (max run %d) | '
          '0x00-run bytes %d (max %d)' % (name, TAIL, LIMIT, above, ff, ffmax, zz, zzmax))

# --- the switch references -------------------------------------------------
matches = {}
for r in csv.reader(open(os.path.join(root, 'work', 'wofch_matches.csv'))):
    if r and len(r) >= 6 and r[0] and r[1] and r[0] != 'wofj_routine':
        try:
            matches[int(r[1], 16)] = (int(r[0], 16), r[2], r[5])
        except ValueError:
            break  # section end

lines = [(int(l[1:7], 16), l.rstrip()[8:].strip())
         for l in open(os.path.join(root, 'work', 'wofch', 'program.lst'), errors='replace')
         if re.match(r'[ >][0-9A-F]{6}  ', l.rstrip())]
idx = {a: i for i, (a, _) in enumerate(lines)}

print('\nROM around the switch 0xED947:',
      ' '.join('%02X' % b for b in ch[0xED930:0xED960]))

for probe in ('FF056A', 'ED947', 'ED946', 'ED948'):
    hits = [(a, t) for a, t in lines if '$' + probe in t]
    print('\nreferences to $%s: %d' % (probe, len(hits)))
    for a, t in hits[:12]:
        head = cowner.get(a)
        wj = matches.get(head, (0, '', ''))
        ctx = lines[max(0, idx[a] - 3):idx[a] + 2]
        print('  %06X  %-34s  routine %06X  wofj %06X sim %s %s'
              % (a, t, head if head else 0, wj[0], wj[1], wj[2][:28]))
        for ca, ct in ctx:
            mark = '->' if ca == a else '  '
            print('     %s %06X  %s' % (mark, ca, ct[:60]))
