"""All 8 walk frames' part entries side by side: is the bob baked into part placement?"""

import struct

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()

ends = [0x71042, 0x7107E, 0x710BA, 0x710EE, 0x7112A, 0x71176, 0x711B2, 0x711EE]
print('frame | part ptr  w1    w2    w3  | x4 part ptr  w1    w2    w3 ...')
for n, end in enumerate(ends, 1):
    start = end - 0x3C
    parts = []
    for i in range(4):
        ptr, w1, w2, w3 = struct.unpack_from('>IHHH', mem, start + i * 10)
        parts.append((ptr, w1, w2, w3))
    print('%d: %s' % (n, '  '.join('%06X %04X %04X %04X' % p for p in parts)))

# and the two words between part 4 and the box tail (the possible anchor/Z words)
print('\ntail words per frame (after 4 parts, before box ids):')
for n, end in enumerate(ends, 1):
    start = end - 0x3C
    tail = mem[start + 40:end - 6]
    print('%d: %s' % (n, ' '.join('%02X' % b for b in tail)))
