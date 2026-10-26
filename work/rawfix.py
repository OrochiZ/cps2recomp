"""Raw-pass fix: table bases taken from the DECODER text (hardware truth), never from my
own displacement arithmetic. Re-scans wofch's undecoded 4EFB/4EBB sites, walks weakly,
writes jump_tables_rawfix.csv; also recounts orphan routine heads with the fixed
reference-format metric."""

import csv
import os
import re
import struct
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import m68k  # noqa: E402

work = os.path.join(root, 'work')
ch = open(os.path.join(work, 'wofch_program.bin'), 'rb').read()
LIMIT = 0x100000

decoded = set()
for l in open(os.path.join(work, 'wofch', 'program.lst'), errors='replace'):
    m = re.match(r'[ >]([0-9A-F]{6})  ', l.rstrip())
    if m:
        decoded.add(int(m.group(1), 16))

already = set()
for name in ('jump_tables_static.csv', 'jump_tables_weak.csv', 'jump_tables_passE.csv'):
    for r in csv.reader(open(os.path.join(work, 'wofch', 'ghidra_export', name))):
        if r and r[0] != 'site_hex':
            already.add(int(r[0], 16))


def ok(t):
    return (not t & 1) and 0x400 <= t < LIMIT and m68k.decode(ch, t).text != '?'


rows = []
for a in range(0x400, LIMIT - 4, 2):
    if a in decoded or a in already or ch[a] != 0x4E or ch[a + 1] not in (0xFB, 0xBB):
        continue
    insn = m68k.decode(ch, a)
    m = re.match(r'(?:jmp|jsr) \$([0-9A-F]+)\(pc,', insn.text)
    if not m:
        continue
    base = int(m.group(1), 16)
    if not 0x400 <= base < LIMIT:
        continue
    for kind, step in ((0, 2), (1, 4)):
        if kind == 1 and base & 3:
            continue
        n, at = 0, base
        while at + step <= LIMIT:
            t = (struct.unpack_from('>I', ch, at)[0] if kind
                 else base + struct.unpack_from('>h', ch, at)[0])
            if not ok(t):
                break
            n += 1
            at += step
        if n >= 2:
            rows.append((a, base, kind, n))
            break

with open(os.path.join(work, 'wofch', 'ghidra_export', 'jump_tables_rawfix.csv'), 'w',
          newline='') as f:
    w = csv.writer(f)
    w.writerow(['site_hex', 'base_hex', 'kind', 'entries_matched'])
    w.writerows([['%06X' % r[0], '%06X' % r[1], r[2], r[3]] for r in rows])
print('rawfix tables: %d (%d entries)' % (len(rows), sum(r[3] for r in rows)))
for r in rows[:10]:
    print('  site %06X -> base %06X kind %d run %d' % r)
for probe in (0x4D78, 0x506BC, 0x128CC, 0x17CD2):
    hit = [r for r in rows if r[0] == probe]
    print('%06X: %s' % (probe, hit if hit else 'still nothing'))

# orphan recount: listing texts reference targets as $%X (no zero padding)
text_all = []
for l in open(os.path.join(work, 'wofch', 'program.lst'), errors='replace'):
    m = re.match(r'[ >][0-9A-F]{6}  (.*)', l.rstrip())
    if m:
        text_all.append(m.group(1))
blob = ' '.join(text_all)
heads = sorted(int(r[0], 16) for r in
               csv.reader(open(os.path.join(work, 'wofch', 'ghidra_export', 'routines.csv')))
               if r and r[0] != 'routine_address_hex')
orphans = [h for h in heads if ('$%X' % h) not in blob]
print('\norphan heads (fixed metric): %d of %d (%.0f%%)'
      % (len(orphans), len(heads), 100.0 * len(orphans) / len(heads)))
print('0x1ADA6 still orphan:', 0x1ADA6 in orphans)
