"""Audit: every even-address 4EFB/4EBB/4EF8/4EB8 hit in the ROM, classified against what
the applied tables already cover, and why the rest failed."""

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


def run_at(base, decoded_only=True):
    """(length, kind) of the longest run: 0 word offsets, 1 long pointers, 2 byte offsets,
    3 word absolutes."""
    def ok(t):
        return (not t & 1) and (t in decoded if decoded_only
                                else (0x400 <= t < LIMIT and m68k.decode(mem, t).text != '?'))
    best = (0, 0)
    for kind, step in ((0, 2), (1, 4), (2, 1), (3, 2)):
        if kind == 1 and base & 3:
            continue
        n, a = 0, base
        while a + step <= LIMIT:
            if kind == 0:
                t = base + sext16(struct.unpack_from('>H', mem, a)[0])
            elif kind == 1:
                t = struct.unpack_from('>I', mem, a)[0]
            elif kind == 2:
                t = base + sext8(mem[a])
            else:
                t = struct.unpack_from('>H', mem, a)[0]
            if not ok(t):
                break
            n += 1
            a += step
        if n > best[0]:
            best = (n, kind)
    return best


# what 0x1C1D4 looks like
for probe in (0x1C1D4,):
    print('%06X: bytes %s' % (probe, ' '.join('%02X' % b for b in mem[probe - 4:probe + 8])))
    print('  decoded: %s  text: %s  table applied: %s'
          % (probe in decoded, text.get(probe, '-'), probe in applied))
    if probe in decoded:
        insn = m68k.decode(mem, probe)
        print('  decoder says: %s' % insn.text)

hits = {0xFB: [], 0xBB: [], 0xF8: [], 0xB8: []}
for a in range(0x400, LIMIT - 4, 2):
    if mem[a] == 0x4E and mem[a + 1] in hits:
        hits[mem[a + 1]].append(a)

cls = {'covered': 0, 'decoded_new_table': [], 'decoded_no_table': 0, 'undecoded': 0,
       'undecoded_table': []}
for op, sites in hits.items():
    for a in sites:
        if a in applied:
            cls['covered'] += 1
            continue
        if a in decoded:
            m = re.match(r'(?:jmp|jsr) \$([0-9A-F]+)\(pc,', text.get(a, ''))
            if m:
                base = int(m.group(1), 16)
                run, kind = run_at(base)
                if run >= 2:
                    cls['decoded_new_table'].append((a, base, kind, run))
                elif run_at(base, decoded_only=False)[0] >= 2:
                    cls['decoded_no_table'] += 1  # weak: targets decode but not in set
                else:
                    cls['decoded_no_table'] += 1
            else:
                cls['decoded_no_table'] += 1
        else:
            if op in (0xFB, 0xBB):
                brief = struct.unpack_from('>H', mem, a + 2)[0]
                if not brief & 0x0100:
                    disp = sext8(brief & 0xFF)
                    base = a + 4 + disp
                    run, kind = run_at(base)
                    if run >= 2:
                        cls['undecoded_table'].append((a, base, kind, run))
                        continue
            cls['undecoded'] += 1

print('\nhits: 4EFB %d, 4EBB %d, 4EF8 %d, 4EB8 %d' % tuple(len(hits[k]) for k in (0xFB, 0xBB, 0xF8, 0xB8)))
print('covered by applied tables: %d' % cls['covered'])
print('decoded sites with a table found by EXTENDED forms (byte offsets / word absolutes): %d'
      % len(cls['decoded_new_table']))
print('decoded sites still without a table (targets outside decoded set, or odd forms): %d'
      % cls['decoded_no_table'])
print('undecoded hits: %d (real tables among them: %d, rest are data false positives)'
      % (cls['undecoded'] + len(cls['undecoded_table']), len(cls['undecoded_table'])))
print('\nsample of extended-form finds:')
for a, base, kind, run in cls['decoded_new_table'][:10]:
    print('  site %06X -> base %06X kind %d run %d  (%s)'
          % (a, base, kind, run, text.get(a, '?')))
