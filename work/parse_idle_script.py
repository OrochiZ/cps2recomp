"""Parses the whole idle animation script (until the loop-back jump) and dumps one part."""

import struct

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()

at = 0x707FE
n = 0
while True:
    a6, data, dur = struct.unpack_from('>IIh', mem, at)
    if dur < 0:
        jump = struct.unpack_from('>I', mem, at + 10)[0]
        print('%2d. @%06X: desc=%06X data=%08X dur=%d (neg) -> JUMP %06X%s'
              % (n, at, a6, data, dur & 0x7FFF, jump,
                 '  *** LOOP BACK' if jump == 0x707FE else ''))
        break
    print('%2d. @%06X: desc=%06X data=%08X dur=%d' % (n, at, a6, data, dur))
    at += 10
    n += 1
    if n > 40:
        print('...no terminator within 40 entries')
        break

print('\npart library bytes at the first frame\'s first part (07237A, 32 bytes):')
at = 0x7237A
for row in range(2):
    off = at + row * 16
    print('  %06X: %s' % (off, ' '.join('%02X' % b for b in mem[off:off + 16])))
