"""A miniature BinDiff: discovers wofch's routines (reset+vector seeds + full-window guess),
then matches wofj routines to wofch routines by canonical instruction windows (absolute
addresses masked, so relocated code still matches). Output: correspondence table, the
removed (wofj-only) and NEW (wofch-only) routines."""

import csv
import os
import re
import sys
from collections import Counter

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import guess as guesser  # noqa: E402
import recomp  # noqa: E402

LIMIT = 0x100000
WINDOW = 5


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
    return routines, blocks, insns


def canon(text):
    return re.sub(r'\$[0-9A-Fa-f]+', '$#', text)


jf = open(os.path.join(root, 'work', 'wofj', 'program.bin'), 'rb').read()
ch = open(os.path.join(root, 'work', 'wofch_program.bin'), 'rb').read()

rj, bj, ij = discover(jf)
rc, bc, ic = discover(ch)
print('wofj: %d instructions, %d routines   wofch: %d instructions, %d routines'
      % (len(ij), len(rj), len(ic), len(rc)))


def routine_streams(routines, blocks, insns):
    streams = {}
    for head, members in routines:
        addrs = []
        for blk in members:
            addrs.extend(i.addr for i in blocks[blk].insns)
        streams[head] = [canon(insns[a].text) for a in sorted(addrs)]
    return streams


sj = routine_streams(rj, bj, ij)
sc = routine_streams(rc, bc, ic)

# window index: hash -> which routines of which side contain it
table = {}
for side, streams in (('j', sj), ('c', sc)):
    for head, seq in streams.items():
        for i in range(len(seq) - WINDOW + 1):
            table.setdefault(hash(tuple(seq[i:i + WINDOW])), {side: set()}).setdefault(
                side, set()).add(head)

votes = Counter()
for h, sides in table.items():
    if 'j' in sides and 'c' in sides:
        jh = min(sides['j'])
        chh = min(sides['c'])
        votes[(jh, chh)] += len(sides['j']) * len(sides['c'])

pairs = {}
for (jh, chh), v in votes.items():
    if v < 3:
        continue
    sim = v / max(1, min(len(sj[jh]), len(sc[chh])))
    if sim > 1.0:
        sim = 1.0
    if jh not in pairs or pairs[jh][1] < sim:
        pairs[jh] = (chh, sim)

rows = sorted(((jh, chh, sim) for jh, (chh, sim) in pairs.items() if sim >= 0.15),
              key=lambda r: -len(sj[r[0]]))
new = sorted(set(sc) - {r[1] for r in rows})
gone = sorted(set(sj) - {r[0] for r in rows})
print('matched pairs: %d  |  NEW in wofch: %d routines (%d insns)  |  gone from wofj: %d'
      % (len(rows), len(new), sum(len(sc[h]) for h in new), len(gone)))

names = {}
for r in csv.reader(open(os.path.join(root, 'work', 'wofj', 'ghidra_export', 'csharp_claims.csv'))):
    if r and r[0] != 'address_hex' and r[8]:
        names.setdefault(int(r[0], 16), r[8][:36])

with open(os.path.join(root, 'work', 'wofch_matches.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['wofj_routine', 'wofch_routine', 'similarity', 'wofj_insns', 'wofch_insns',
                'wofj_name'])
    for jh, chh, sim in rows:
        w.writerow(['%06X' % jh, '%06X' % chh, '%.2f' % sim, len(sj[jh]), len(sc[chh]),
                    names.get(jh, '')])
    w.writerow(['NEW in wofch routine', 'insns'])
    for h in sorted(new, key=lambda h: -len(sc[h])):
        w.writerow(['%06X' % h, len(sc[h])])
    w.writerow(['GONE from wofj routine', 'insns', 'name'])
    for h in sorted(gone, key=lambda h: -len(sj[h])):
        w.writerow(['%06X' % h, len(sj[h]), names.get(h, '')])

print('top matches:')
for jh, chh, sim in rows[:10]:
    print('  %06X <-> %06X  %.2f  (%d/%d)  %s' % (jh, chh, sim, len(sj[jh]), len(sc[chh]),
                                                  names.get(jh, '')))
print('largest NEW wofch routines:')
for h in sorted(new, key=lambda h: -len(sc[h]))[:10]:
    print('  %06X  %d insns' % (h, len(sc[h])))
print('largest GONE wofj routines:')
for h in sorted(gone, key=lambda h: -len(sj[h]))[:10]:
    print('  %06X  %d insns  %s' % (h, len(sj[h]), names.get(h, '')))
