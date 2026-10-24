"""Extracts the per-frame global tile-Y (the walk bob) for all 9 frames."""

import struct

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()

# frames 2-8: block starts are the previous frame's end; inline records: [hdr 2B][tile x y ?]*4 + tail
starts = {2: 0x71042, 3: 0x7107E, 4: 0x710BA, 5: 0x710EE, 6: 0x7112A, 7: 0x71176, 8: 0x711B2}
ends = {2: 0x7107E, 3: 0x710BA, 4: 0x710EE, 5: 0x7112A, 6: 0x71176, 7: 0x711B2, 8: 0x711EE}

print('frame  size  header  tile-records (tile, x, y):')
ys = {}
for f in sorted(starts):
    lo, hi = starts[f], ends[f]
    hdr = struct.unpack_from('>H', mem, lo)[0]
    recs = []
    at = lo + 2
    while at + 8 <= hi - 14 and len(recs) < 8:  # tail is 14 bytes
        tile, x, y = struct.unpack_from('>hhh', mem, at)
        if abs(x) < 64 and 0 <= y < 256:   # plausible placement
            recs.append((tile, x, y))
            at += 8
        else:
            break
    ys[f] = recs
    print('%d     %4d   %04X   %s' % (f, hi - lo, hdr,
          '  '.join('%04X,%+d,%d' % r for r in recs)))

# frame 1: pointer-based; its first part library at 0x7237A: [0823][0007][FFE8][0076][1301]
print('\nframe 1 library record ys: 0076 0056 0046 ... (from 07237A)')
