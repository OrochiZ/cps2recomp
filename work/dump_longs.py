"""Dumps the outer 5-slot longword table at 0x1AD4A and the nested longword dispatch
tables (normal 0x1AE04 vs enhanced 0x1EEC6) of the enhanced state machine."""

import struct

work = r'G:\EmuSrc\cps2recomp\work'
ch = open(work + r'\wofch_program.bin', 'rb').read()


def longs(base, n):
    return [struct.unpack_from('>I', ch, base + 4 * i)[0] for i in range(n)]


print('outer table @1AD4A (5 entries, dispatched from 1AD44):')
print('  ', ' '.join('%06X' % v for v in longs(0x1AD4A, 5)))

for tag, base in (('normal  @1AE04', 0x1AE04), ('enhanced@1EEC6', 0x1EEC6)):
    vals = []
    a = base
    while a + 4 <= 0x100000:
        v = struct.unpack_from('>I', ch, a)[0]
        if v & 1 or not 0x400 <= v < 0x100000:
            break
        vals.append(v)
        a += 4
    print('%s: %d entries' % (tag, len(vals)))
    print('  ', ' '.join('%06X' % v for v in vals[:12]))
