"""Assembles wofch's 68000 program from its zip and byte-diffs it against wofj, annotating
where every changed region falls in wofj's analysis (code routine / data / free space)."""

import csv
import os
import re
import struct
import zipfile
import zlib

ROMS = r'G:\Game\Mame32\roms'
work = r'G:\EmuSrc\cps2recomp\work'
LIMIT = 0x100000

z = zipfile.ZipFile(os.path.join(ROMS, 'wofch.zip'))
bycrc = {}
for info in z.infolist():
    d = z.read(info)
    bycrc.setdefault(zlib.crc32(d) & 0xffffffff, d)

PROGRAM = [0x4e0b8dee, 0xd0937a8d]  # tk2=ch=_23.8f @0, tk2=ch=_22.7f @0x80000
missing = ['%08X' % c for c in PROGRAM if c not in bycrc]
if missing:
    raise SystemExit('wofch.zip lacks the program ROMs: %s' % missing)


def swap16(d):
    out = bytearray(len(d))
    out[0::2] = d[1::2]
    out[1::2] = d[0::2]
    return bytes(out)


ch = b''.join(swap16(bycrc[c]) for c in PROGRAM)
assert len(ch) == LIMIT
open(os.path.join(work, 'wofch_program.bin'), 'wb').write(ch)

jf = open(os.path.join(work, 'wofj', 'program.bin'), 'rb').read()

# changed-byte regions (contiguous at 16-byte granularity)
changed = bytearray(LIMIT)
n_diff = 0
for i in range(LIMIT):
    if ch[i] != jf[i]:
        changed[i] = 1
        n_diff += 1
print('wofch program assembled (%d bytes); differing bytes vs wofj: %d (%.1f%%)'
      % (LIMIT, n_diff, 100.0 * n_diff / LIMIT))

# wofj analysis: decoded instruction addresses and their routine assignment
decoded = set(int(l[1:7], 16) for l in open(os.path.join(work, 'wofj', 'program.lst'),
                                            errors='replace')
              if l[:1] in ('>', ' ') and len(l) > 7 and l[1] != ' ')
routine = {}
for row in csv.reader(open(os.path.join(work, 'wofj', 'ghidra_export', 'blocks.csv'))):
    if row and row[0] != 'block_start_hex':
        routine[int(row[0], 16)] = int(row[1], 16)
# C# names where they exist (from BasePreImp-era codemap synthesis is not per-address;
# use the csharp claims by address as name source)
names = {}
for r in csv.reader(open(os.path.join(work, 'wofj', 'ghidra_export', 'csharp_claims.csv'))):
    if r and r[0] != 'address_hex' and r[8]:
        names.setdefault(int(r[0], 16), r[8][:40])

# merge changed bytes into regions
regions = []
i = 0
while i < LIMIT:
    if changed[i]:
        j = i
        while j < LIMIT and (changed[j] or (j + 16 < LIMIT and any(changed[j:j + 16]))):
            j += 1
        regions.append((i, j))
        i = j
    else:
        i += 1

out = [['region_start', 'region_end', 'bytes', 'wofj_context']]
code_regions = 0
for lo, hi in regions:
    inside = sum(1 for a in range(lo, hi, 2) if a in decoded)
    span = hi - lo
    ctx = 'code' if inside * 2 > span * 0.5 else ('partly code' if inside else 'data/free')
    if ctx == 'code':
        code_regions += 1
    head = routine.get(lo) or routine.get(lo + (lo & 1))
    label = ('%06X' % head if head else '')
    nm = names.get(lo) or (names.get(head) if head else None)
    out.append(['%06X' % lo, '%06X' % hi, span, ctx + ((' r:%s' % label) if label else '')
                + ((' n:%s' % nm) if nm else '')])

with open(os.path.join(work, 'wofch_diff_regions.csv'), 'w', newline='') as f:
    csv.writer(f).writerows(out)
print('changed regions: %d (of which >50%% inside wofj code: %d)'
      % (len(regions), code_regions))
big = sorted(regions, key=lambda r: r[1] - r[0], reverse=True)[:12]
for lo, hi in big:
    inside = sum(1 for a in range(lo, hi, 2) if a in decoded)
    print('  %06X-%06X %6d bytes  code:%d%%' % (lo, hi, hi - lo, 200 * inside // max(1, hi - lo)))
