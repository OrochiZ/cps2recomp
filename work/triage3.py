"""1) Why were 0x4D78 / 0x506BC / 0x128CC / 0x17CD2 left undone?  2) The pass-E byte
signature, from a real instance.  3) What is at 0x1ADA6, and how many routine heads are
orphans (false-function candidates)?"""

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
text = {}
for l in open(os.path.join(work, 'wofch', 'program.lst'), errors='replace'):
    m = re.match(r'[ >]([0-9A-F]{6})  (.*)', l.rstrip())
    if m:
        a = int(m.group(1), 16)
        decoded.add(a)
        text[a] = m.group(2).split(';')[0].strip()


def sext8(b):
    return b - 0x100 if b >= 0x80 else b


print('=== the four unfinished sites ===')
for site in (0x4D78, 0x506BC, 0x128CC, 0x17CD2):
    op = struct.unpack_from('>H', ch, site)[0]
    ext = struct.unpack_from('>H', ch, site + 2)[0]
    insn = m68k.decode(ch, site)
    print('%06X: bytes %04X %04X   decoded: %s   in-listing: %s   ext-full-form: %s'
          % (site, op, ext, text.get(site, insn.text + ' (not decoded)'), site in decoded,
             bool(ext & 0x0100) if op in (0x4EFB, 0x4EBB) else '-'))
    if op in (0x4EFB, 0x4EBB) and not ext & 0x0100:
        base = site + 4 + sext8(ext & 0xFF)
        words = ['%04X' % struct.unpack_from('>H', ch, base + 2 * i)[0] for i in range(6)]
        print('        base %06X words: %s' % (base, ' '.join(words)))
        for i in range(6):
            t = base + struct.unpack_from('>h', ch, base + 2 * i)[0]
            print('          entry %d -> %06X  decode: %s' % (i, t, m68k.decode(ch, t).text[:40]))

print('\n=== pass-E signature (real bytes at 0x1AD44 and its jump) ===')
print('0x1AD44:', ' '.join('%02X' % b for b in ch[0x1AD44:0x1AD4A]))
print('0x1AD48:', ' '.join('%02X' % b for b in ch[0x1AD48:0x1AD4C]))

print('\n=== what is at 0x1ADA6 ===')
for a in range(0x1AD90, 0x1ADD0, 2):
    t = text.get(a)
    print('  %06X  %s' % (a, t if t else '(not decoded)'))

print('\n=== orphan routine heads (no inbound reference anywhere in the listing) ===')
all_text = ' '.join(text.values())
heads = sorted(int(r[0], 16) for r in
               csv.reader(open(os.path.join(work, 'wofch', 'ghidra_export', 'routines.csv')))
               if r and r[0] != 'routine_address_hex')
orphans = [h for h in heads if ('%06X' % h) not in all_text and h != int.from_bytes(ch[4:8], 'big')]
print('heads: %d, orphans (nothing anywhere references them): %d (%.0f%%)'
      % (len(heads), len(orphans), 100.0 * len(orphans) / len(heads)))
print('sample:', ', '.join('%06X' % h for h in orphans[:15]))
print('0x1ADA6 in heads:', 0x1ADA6 in heads, '; is orphan:', 0x1ADA6 in orphans)
