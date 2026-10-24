"""Feeds the two human-tier blind-spot lists back into recomp's entries.txt:
the 182 hand-maintained function entries the translation never covered, and the 35 C# CODEMAP
TX addresses static+dynamic never saw. recomp's own 'data a guess took for code' count will
judge their quality when we re-translate."""

import csv
import re

work = r'G:\EmuSrc\cps2recomp\work\wofj'
LIMIT = 0x100000

decoded = set(int(l[1:7], 16) for l in open(work + r'\program.lst', errors='replace')
              if l[:1] in ('>', ' ') and len(l) > 7 and l[1] != ' ')
rows = [r for r in csv.reader(open(work + r'\ghidra_export\basepreimp_functions.csv'))
        if r and r[0] != 'entry']
hand = sorted(set(int(a, 16) for a, t in rows if t == '0' and int(a, 16) not in decoded))
tx = sorted(set(int(r[0], 16) for r in csv.reader(open(work + r'\ghidra_export\csharp_claims.csv'))
                if r and r[0] != 'address_hex' and r[2] == 'TX'))

old = set()
for line in open(work + r'\entries.txt'):
    line = line.split('#')[0].strip()
    if line:
        old.add(int(line, 16))

add_hand = [a for a in hand if a not in old and not a & 1 and a < LIMIT]
add_tx = [a for a in tx if a not in old and not a & 1 and a < LIMIT]
print('entries before: %d; adding %d hand + %d TX' % (len(old), len(add_hand), len(add_tx)))

with open(work + r'\entries.txt', 'w') as f:
    f.write('# Places the game\'s code was seen to reach in ways the translator cannot follow\n')
    f.write('# (runtime JMP/JSR/BSR targets from D:\\Test\\FbaSrc\\bin\\wofj_edge_hit.edge)\n')
    f.write('# (hand-maintained BasePreImp function entries the translation never covered)\n')
    f.write('# (C# CODEMAP TX addresses: claims at addresses static and dynamic never saw)\n')
    for e in sorted(old | set(add_hand) | set(add_tx)):
        f.write('%06X\n' % e)
print('entries after: %d' % (len(old) + len(add_hand) + len(add_tx)))
