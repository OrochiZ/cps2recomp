"""Pass E: the indexed-load dispatch idiom 'movea.l $T(pc,dX.w),aN ... jmp/jsr (aN)' --
the table at T is longword pointers. Found for both wofj and wofch; wofj's CSV is written
for later application, wofch's for now."""

import csv
import os
import re
import struct

work = r'G:\EmuSrc\cps2recomp\work'
LIMIT = 0x100000


def load(game):
    mem = open(os.path.join(work, 'wofj' if game == 'wofj' else '', 'program.bin'),
               'rb').read() if game == 'wofj' else open(os.path.join(work, 'wofch_program.bin'),
                                                        'rb').read()
    lst = []
    for l in open(os.path.join(work, game, 'program.lst'), errors='replace'):
        m = re.match(r'[ >]([0-9A-F]{6})  (.*)', l.rstrip())
        if m:
            lst.append((int(m.group(1), 16), m.group(2).split(';')[0].strip()))
    return mem, lst


for game in ('wofj', 'wofch'):
    mem, lst = load(game)
    decoded = {a for a, _ in lst}
    rows = []
    for i, (a, t) in enumerate(lst):
        m = re.match(r'movea?\.l \$([0-9A-F]+)\(pc,d\d\.w\),a([0-7])', t)
        if not m:
            continue
        base, reg = int(m.group(1), 16), m.group(2)
        # the register jump within the next 3 instructions
        site = None
        for j in range(i + 1, min(i + 4, len(lst))):
            if re.match(r'(jmp|jsr) \(a' + reg + '\)', lst[j][1]):
                site = lst[j][0]
                break
            if re.search(r',a' + reg + '$', lst[j][1]) or re.match(r'[a-z.]+ \(a' + reg + '\)', lst[j][1]):
                break  # register redefined or used
        if site is None:
            continue
        if base & 3 or not 0x400 <= base < LIMIT:
            continue
        n, at = 0, base
        while at + 4 <= LIMIT:
            v = struct.unpack_from('>I', mem, at)[0]
            if v & 1 or v >= LIMIT or v not in decoded:
                break
            n += 1
            at += 4
        if n >= 2:
            rows.append((site, base, n))
    out = os.path.join(work, game, 'ghidra_export', 'jump_tables_passE.csv')
    with open(out, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['site_hex', 'base_hex', 'kind', 'entries_matched'])
        w.writerows([['%06X' % r[0], '%06X' % r[1], 1, r[2]] for r in rows])
    print('%s: indexed-load dispatch tables: %d (%d entries)'
          % (game, len(rows), sum(r[2] for r in rows)))
