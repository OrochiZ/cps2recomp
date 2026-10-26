"""The switch routine: dumps the wofch routine containing 0xED944, searches every encoding
of an FF056A access (absolute, and as a5-relative displacement -0x7A96), compares with the
routine's wofj counterpart, and counts how much of each program's data tail its code
actually references (the dead-data question)."""

import csv
import os
import re
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import m68k  # noqa: E402

work = os.path.join(root, 'work')
jf = open(os.path.join(work, 'wofj', 'program.bin'), 'rb').read()
ch = open(os.path.join(work, 'wofch_program.bin'), 'rb').read()


def load_lst(path):
    out = []
    for l in open(path, errors='replace'):
        m = re.match(r'([ >])([0-9A-F]{6})  (.*)', l.rstrip())
        if m:
            out.append((int(m.group(2), 16), m.group(3).strip()))
    return out


cl = load_lst(os.path.join(work, 'wofch', 'program.lst'))
jl = load_lst(os.path.join(work, 'wofj', 'program.lst'))
cidx = {a: i for i, (a, _) in enumerate(cl)}

# the routine containing 0xED944: walk back to the nearest block start ('>' marks)
i = cidx[0xED944] if 0xED944 in cidx else max(k for k, (a, _) in enumerate(cl) if a < 0xED944)
head = i
while head > 0 and cl[head][1][0] != '>':
    head -= 1
print('switch site 0xED944 is inside a block; listing 0xED930-0xED980 region:')
for a, t in cl:
    if 0xED920 <= a <= 0xED990:
        print('  %06X  %s' % (a, t))

# every plausible encoding of the FF056A access
pats = ('FF056A', '7A96(a', '56A(a', '-0x7A96')
for p in pats:
    hits = [(a, t) for a, t in cl if p in t]
    print('\npattern %-8s in wofch: %d hits' % (p, len(hits)))
    for a, t in hits[:8]:
        print('   %06X  %s' % (a, t))

# dead-data accounting: absolute references from each program's code into its own tail
TAIL = 0x63248
for name, lst in (('wofj', jl), ('wofch', cl)):
    n = 0
    for a, t in lst:
        for v in re.findall(r'\$([0-9A-F]{5,6})\b', t):
            if TAIL <= int(v, 16) < 0x100000:
                n += 1
                break
    print('%s: instructions referencing tail data: %d of %d (%.1f%%)'
          % (name, n, len(lst), 100.0 * n / len(lst)))
