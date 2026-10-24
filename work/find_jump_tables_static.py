"""Smart traversal over ALL indirect-jump sites, with no recordings needed.

Three passes:
  A. decoded 'jmp/jsr $T(pc,dN)' sites: the table base T is in the decoded text
  B. decoded 'jmp/jsr (aN)' sites: a short backwards slice finds 'lea/movea.l #$X,aN'
  C. raw byte scan of UN-decoded regions for 4EFB/4EBB: the brief extension word carries
     the base; the site is real only if the table's entries point at decoded code
A table is accepted when a run of >= 2 entries (16-bit offsets from the base, or absolute
longwords) lands on decoded instructions. Writes jump_tables_static.csv (site, base, kind,
entries, plus 'new' for pass-C sites the analysis had never seen) and prints entry
candidates for recomp.
"""

import csv
import re
import struct

work = r'G:\EmuSrc\cps2recomp\work\wofj'
mem = open(work + r'\program.bin', 'rb').read()
LIMIT = 0x100000

lines = [l.rstrip() for l in open(work + r'\program.lst', errors='replace')]
order = []
text = {}
for l in lines:
    m = re.match(r'[ >]([0-9A-F]{6})  (.*)', l)
    if m:
        a = int(m.group(1), 16)
        order.append(a)
        text[a] = m.group(2).split(';')[0].strip()
decoded = set(order)

already = set()
for r in csv.reader(open(work + r'\ghidra_export\jump_tables.csv')):
    if r and r[0] != 'site_hex':
        already.add((int(r[0], 16), int(r[1], 16)))


def sext16(w):
    return w - 0x10000 if w >= 0x8000 else w


def run_at(base):
    """(length, kind) of the longest run of entries mapping onto decoded code."""
    best = (0, 0)
    for kind, step in ((0, 2), (1, 4)):
        if kind == 1 and base & 3:
            continue
        n, a = 0, base
        while a + step <= LIMIT:
            t = (struct.unpack_from('>I', mem, a)[0] if kind
                 else base + sext16(struct.unpack_from('>H', mem, a)[0]))
            if t & 1 or t not in decoded:
                break
            n += 1
            a += step
        if n > best[0]:
            best = (n, kind)
    return best


found = []          # site, base, kind, run, tag
new_sites = []
# pass A: pc-relative indexed jumps -- the base is in the text
for a in order:
    t = text[a]
    m = re.match(r'(?:jmp|jsr) \$([0-9A-F]+)\(pc,', t)
    if m:
        base = int(m.group(1), 16)
        run, kind = run_at(base)
        if run >= 2 and (a, base) not in already:
            found.append((a, base, kind, run, 'pc-rel'))
# pass B: register jumps -- look back for an immediate address into the same register
for i, a in enumerate(order):
    t = text[a]
    m = re.match(r'(?:jmp|jsr) \(a([0-7])\)', t)
    if not m:
        continue
    reg = m.group(1)
    for j in range(i - 1, max(-1, i - 9), -1):
        prev = text[order[j]]
        mm = re.match(r'(?:lea|movea\.l) #?\$([0-9A-F]+),a' + reg, prev)
        if mm:
            base = int(mm.group(1), 16)
            run, kind = run_at(base)
            if run >= 2 and (a, base) not in already:
                found.append((a, base, kind, run, 'lea'))
            break
        if re.match(r'(?:move|lea).*\(a' + reg + '\)', prev) or re.match(r'[a-z]+ a' + reg + ',', prev):
            break  # the register is redefined by something we cannot fold
# pass C: raw 4EFB/4EBB in regions the analysis never decoded
for a in range(0x400, LIMIT - 4, 2):
    if a in decoded:
        continue
    if mem[a] != 0x4E or mem[a + 1] not in (0xFB, 0xBB):
        continue
    brief = struct.unpack_from('>H', mem, a + 2)[0]
    if brief & 0x0100:  # full extension word: not the brief table form
        continue
    disp = brief & 0xFF
    if disp >= 0x80:
        disp -= 0x100
    base = a + 4 + disp
    if not 0x400 <= base < LIMIT:
        continue
    run, kind = run_at(base)
    if run >= 2:
        found.append((a, base, kind, run, 'raw'))
        new_sites.append(a)

# pass D: 'jmp/jsr ($xxxx).w' -- one pointer at an absolute short address (4EF8/4EB8);
# valid when that longword lands on decoded code, whether or not the site itself is decoded
for a in range(0x400, LIMIT - 2, 2):
    if mem[a] != 0x4E or mem[a + 1] not in (0xF8, 0xB8):
        continue
    p = struct.unpack_from('>h', mem, a + 2)[0]
    if not 0x400 <= p < LIMIT or p + 4 > LIMIT:
        continue
    target = struct.unpack_from('>I', mem, p)[0]
    if target & 1 or target not in decoded or (a, p) in already:
        continue
    found.append((a, p, 1, 1, 'ptr'))
    if a not in decoded:
        new_sites.append(a)

with open(work + r'\ghidra_export\jump_tables_static.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['site_hex', 'base_hex', 'kind', 'entries_matched', 'pass'])
    w.writerows([['%06X' % r[0], '%06X' % r[1], r[2], r[3], r[4]] for r in found])

import collections
print('tables found: %d (%s)' % (len(found), dict(collections.Counter(r[4] for r in found))))
print('already applied before (skipped): %d' % len(already))
if 0x1C1DE in [r[0] for r in found]:
    r = [r for r in found if r[0] == 0x1C1DE][0]
    print('0x1C1DE: table %06X %s, %d entries' % (r[1], 'longs' if r[2] else 'words', r[3]))
else:
    print('0x1C1DE: still nothing (not decoded, and no 4EFB/4EBB brief form there)')
if (0x39570, 0x39574) in already:
    print('0x39570: already applied in the 623')
elif 0x39570 in [r[0] for r in found]:
    r = [r for r in found if r[0] == 0x39570][0]
    print('0x39570: table %06X %s, %d entries' % (r[1], 'longs' if r[2] else 'words', r[3]))
print('NEW sites outside the decoded set (entries candidates for recomp): %s'
      % (', '.join('%06X' % a for a in new_sites[:20]) or 'none'))
