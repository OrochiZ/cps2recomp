"""Raw bytes of walk frames 2 and 4, to nail the inline tile-record format and the y bob."""

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()

for lo, hi, name in ((0x71042, 0x7107E, 'frame2 (071042-07107E)'),
                     (0x710BA, 0x710EE, 'frame4 (0710BA-0710EE)')):
    print('%s, %d bytes:' % (name, hi - lo))
    for off in range(lo, hi, 10):
        chunk = mem[off:min(off + 10, hi)]
        words = ' '.join('%04X' % int.from_bytes(chunk[i:i + 2], 'big') for i in range(0, len(chunk), 2))
        print('  +%02X %06X: %s' % (off - lo, off, words))
