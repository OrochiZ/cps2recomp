import struct

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
for b in (0x0CA8, 0x00D0, 0x02C8, 0x02C0, 0x0300, 0x0418, 0x02F8):
    x0, xs, y0, ys = struct.unpack_from('>hhhh', mem, 0xE4F02 + b)
    print('%04X: x[%d,%d] y[%d,%d]' % (b, x0, x0 + xs, y0, y0 + ys))
