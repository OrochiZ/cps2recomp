"""Exports everything wofch needs for Ghidra in one pass: routine heads (with static call
target flags), code coverage, and the static jump-table list -- from the same discovery
pipeline as wofj, so the two programs' artifacts are directly comparable."""

import csv
import os
import re
import struct
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import guess as guesser  # noqa: E402
import recomp  # noqa: E402

LIMIT = 0x100000
ch = open(os.path.join(root, 'work', 'wofch_program.bin'), 'rb').read()

entries = [int.from_bytes(ch[4:8], 'big')]
for v in range(25, 32):
    t = int.from_bytes(ch[v * 4:v * 4 + 4], 'big')
    if t and not t & 1 and t < LIMIT:
        entries.append(t)
entries = [e for e in dict.fromkeys(entries) if e < LIMIT and not e & 1]
insns, starts, calls = recomp.discover(ch, entries, LIMIT, True)
guessed = guesser.guess(ch, ch, insns, 0x400, LIMIT)
insns, starts, calls = recomp.discover(ch, entries + guessed, LIMIT, True)
blocks = recomp.make_blocks(insns, starts)
first = [entries[0]] + sorted(calls - {entries[0]})
routines = recomp.make_routines(blocks, first,
                                [e for e in entries + guessed if e not in calls] + sorted(starts))
heads = sorted(h for h, _ in routines)
print('wofch: %d insns, %d routines, %d static call targets'
      % (len(insns), len(routines), len(calls)))

out = os.path.join(root, 'work', 'wofch', 'ghidra_export')
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, 'routines.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['routine_address_hex', 'executed', 'call_target', 'dynamic_call_target'])
    w.writerows([['%06X' % h, 0, 1 if h in calls else 0, 0] for h in heads])
with open(os.path.join(out, 'code_covered.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['instruction_address_hex', 'executed'])
    w.writerows([['%06X' % a, 0] for a in sorted(insns)])

# static jump tables (same passes as wofj's finder: pc-rel text, then lea back-slice)
decoded = set(insns)


def sext16(v):
    return v - 0x10000 if v >= 0x8000 else v


def run_at(base):
    best = (0, 0)
    for kind, step in ((0, 2), (1, 4)):
        if kind == 1 and base & 3:
            continue
        n, a = 0, base
        while a + step <= LIMIT:
            t = (struct.unpack_from('>I', ch, a)[0] if kind
                 else base + sext16(struct.unpack_from('>H', ch, a)[0]))
            if t & 1 or t not in decoded:
                break
            n += 1
            a += step
        if n > best[0]:
            best = (n, kind)
    return best


text = {a: insns[a].text for a in insns}
order = sorted(insns)
rows = []
for a in order:
    m = re.match(r'(?:jmp|jsr) \$([0-9A-F]+)\(pc,', text[a])
    if m:
        base = int(m.group(1), 16)
        run, kind = run_at(base)
        if run >= 2:
            rows.append([a, base, kind, run])
for i, a in enumerate(order):
    m = re.match(r'(?:jmp|jsr) \(a([0-7])\)', text[a])
    if not m:
        continue
    for j in range(i - 1, max(-1, i - 9), -1):
        prev = text[order[j]]
        mm = re.match(r'(?:lea|movea\.l) #?\$([0-9A-F]+),a' + m.group(1), prev)
        if mm:
            base = int(mm.group(1), 16)
            run, kind = run_at(base)
            if run >= 2:
                rows.append([order[i], base, kind, run])
            break

with open(os.path.join(out, 'jump_tables_static.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['site_hex', 'base_hex', 'kind', 'entries_matched'])
    w.writerows([['%06X' % r[0], '%06X' % r[1], r[2], r[3]] for r in rows])
print('jump tables located: %d (%d entries total)'
      % (len(rows), sum(r[3] for r in rows)))
