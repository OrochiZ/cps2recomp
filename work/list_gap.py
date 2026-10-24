"""Lists the exact remaining gap: decoded 4EFB/4EBB sites without tables (and why),
plus the undecoded blind-zone sites whose tables validate."""

import csv
import os
import re
import struct
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import m68k  # noqa: E402

work = os.path.join(root, 'work', 'wofj')
mem = open(os.path.join(work, 'program.bin'), 'rb').read()
LIMIT = 0x100000

decoded = set()
text = {}
for l in open(os.path.join(work, 'program.lst'), errors='replace'):
    m = re.match(r'[ >]([0-9A-F]{6})  (.*)', l.rstrip())
    if m:
        a = int(m.group(1), 16)
        decoded.add(a)
        text[a] = m.group(2).split(';')[0].strip()

applied = set()
for name in ('jump_tables.csv', 'jump_tables_static.csv'):
    for r in csv.reader(open(os.path.join(work, 'ghidra_export', name))):
        if r and r[0] != 'site_hex':
            applied.add(int(r[0], 16))


def sext8(b):
    return b - 0x100 if b >= 0x80 else b


def sext16(w):
    return w - 0x10000 if w >= 0x8000 else w


def run_at(base, weak):
    best = (0, 0)
    for kind, step in ((0, 2), (1, 4)):
        if kind == 1 and base & 3:
            continue
        n, a = 0, base
        while a + step <= LIMIT:
            t = (struct.unpack_from('>I', mem, a)[0] if kind
                 else base + sext16(struct.unpack_from('>H', mem, a)[0]))
            good = (not t & 1) and (t in decoded if not weak else
                                     (0x400 <= t < LIMIT and m68k.decode(mem, t).text != '?'))
            if not good:
                break
            n += 1
            a += step
        if n > best[0]:
            best = (n, kind)
    return best


strong, weak_only, single = [], [], []
for a in range(0x400, LIMIT - 4, 2):
    if mem[a] != 0x4E or mem[a + 1] not in (0xFB, 0xBB) or a in applied or a not in decoded:
        continue
    m = re.match(r'(?:jmp|jsr) \$([0-9A-F]+)\(pc,', text.get(a, ''))
    if not m:
        continue
    base = int(m.group(1), 16)
    run, kind = run_at(base, weak=False)
    if run >= 2:
        strong.append((a, base, kind, run))
    else:
        wrun, wkind = run_at(base, weak=True)
        if wrun >= 2:
            weak_only.append((a, base, wkind, wrun, run))
        else:
            single.append((a, base, max(run, wrun)))

blind = []
for a in range(0x400, LIMIT - 4, 2):
    if mem[a] != 0x4E or mem[a + 1] not in (0xFB, 0xBB) or a in decoded:
        continue
    brief = struct.unpack_from('>H', mem, a + 2)[0]
    if brief & 0x0100:
        continue
    base = a + 4 + sext8(brief & 0xFF)
    run, kind = run_at(base, weak=False)
    if run >= 2:
        blind.append((a, base, kind, run))

print('decoded pc-rel sites still open: %d' % (len(strong) + len(weak_only) + len(single)))
print('  strong tables (apply now): %d' % len(strong))
for a, base, kind, run in strong[:12]:
    print('    %06X -> %06X kind %d run %d   %s' % (a, base, kind, run, text[a]))
print('  weak only (targets decode but outside the decoded set): %d' % len(weak_only))
for a, base, kind, run, srun in weak_only[:12]:
    print('    %06X -> %06X kind %d weakrun %d strongrun %d   %s' % (a, base, kind, run, srun, text[a]))
print('  nothing valid (single entry or data targets): %d' % len(single))
print('blind-zone sites with strong tables (new discoveries!): %d' % len(blind))
for a, base, kind, run in blind:
    print('    %06X -> %06X kind %d run %d' % (a, base, kind, run))
