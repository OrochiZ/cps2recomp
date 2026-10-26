"""wofch jump tables, full treatment: weak validation (targets need only decode as
instructions -- the blind-zone case) plus a raw 4EFB/4EBB scan of never-decoded regions,
deduplicated against the 658 already registered. Writes jump_tables_weak.csv."""

import csv
import os
import re
import struct
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import m68k  # noqa: E402

LIMIT = 0x100000
ch = open(os.path.join(root, 'work', 'wofch_program.bin'), 'rb').read()

decoded = set()
text = {}
for l in open(os.path.join(root, 'work', 'wofch', 'program.lst'), errors='replace'):
    m = re.match(r'[ >]([0-9A-F]{6})  (.*)', l.rstrip())
    if m:
        a = int(m.group(1), 16)
        decoded.add(a)
        text[a] = m.group(2).split(';')[0].strip()

already = set()
for r in csv.reader(open(os.path.join(root, 'work', 'wofch', 'ghidra_export',
                                      'jump_tables_static.csv'))):
    if r and r[0] != 'site_hex':
        already.add(int(r[0], 16))


def sext8(b):
    return b - 0x100 if b >= 0x80 else b


def sext16(w):
    return w - 0x10000 if w >= 0x8000 else w


def ok_weak(t):
    return (not t & 1) and 0x400 <= t < LIMIT and m68k.decode(ch, t).text != '?'


def walk(base, strict):
    for kind, step in ((0, 2), (1, 4)):
        if kind == 1 and base & 3:
            continue
        out, a = 0, base
        while a + step <= LIMIT:
            t = (struct.unpack_from('>I', ch, a)[0] if kind
                 else base + sext16(struct.unpack_from('>H', ch, a)[0]))
            good = (not t & 1) and (t in decoded if strict else ok_weak(t))
            if not good:
                break
            out += 1
            a += step
        if out >= 2:
            return kind, out
    return 0, 0


rows = []
# decoded pc-rel sites the strict walk rejected: retry weak
for a in sorted(decoded):
    if a in already:
        continue
    m = re.match(r'(?:jmp|jsr) \$([0-9A-F]+)\(pc,', text.get(a, ''))
    if not m:
        continue
    base = int(m.group(1), 16)
    kind, n = walk(base, strict=False)
    if n >= 2:
        rows.append((a, base, kind, n))
# raw 4EFB/4EBB in never-decoded regions
for a in range(0x400, LIMIT - 4, 2):
    if a in decoded or ch[a] != 0x4E or ch[a + 1] not in (0xFB, 0xBB):
        continue
    brief = struct.unpack_from('>H', ch, a + 2)[0]
    if brief & 0x0100:
        continue
    base = a + 4 + sext8(brief & 0xFF)
    if not 0x400 <= base < LIMIT:
        continue
    kind, n = walk(base, strict=False)
    if n >= 2:
        rows.append((a, base, kind, n))

out = os.path.join(root, 'work', 'wofch', 'ghidra_export', 'jump_tables_weak.csv')
with open(out, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['site_hex', 'base_hex', 'kind', 'entries_matched'])
    w.writerows([['%06X' % r[0], '%06X' % r[1], r[2], r[3]] for r in rows])
print('additional weak tables: %d (%d entries)' % (len(rows), sum(r[3] for r in rows)))
for r in rows[:12]:
    print('  site %06X -> base %06X kind %d run %d' % r)

# audit: what 4EFB/4EBB sites remain with nothing?
uncovered = 0
for a in range(0x400, LIMIT - 4, 2):
    if ch[a] == 0x4E and ch[a + 1] in (0xFB, 0xBB) and a not in already \
            and a not in {r[0] for r in rows}:
        uncovered += 1
print('4EFB/4EBB sites still with no table: %d (byte coincidences in data '
      'or tables whose targets decode as nothing)' % uncovered)
