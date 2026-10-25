# -*- coding: utf-8 -*-
"""4种位/字节序组合测试 + ASCII 渲染最优组合"""
import sys, zipfile
from collections import Counter

z = zipfile.ZipFile(r'G:\game\mame32\roms\wof.zip')
R = [z.read(f'tk2_gfx{i}.rom') for i in (1, 3, 2, 4)]

def glyph(N, lsb=True, swap=False):
    N &= ~1
    px = []
    for y in range(16):
        T = N if y < 8 else N + 8
        B = 16 * T + (y & 7)
        row = []
        for side in range(2):
            r01, r23 = R[1 + 2 * side], R[0 + 2 * side]
            b_hi, b_lo = r01[2 * B], r01[2 * B + 1]
            c_hi, c_lo = r23[2 * B], r23[2 * B + 1]
            if swap:
                b_hi, b_lo = b_lo, b_hi
                c_hi, c_lo = c_lo, c_hi
            for j in range(8):
                bit = j if lsb else 7 - j
                p0 = (b_lo >> bit) & 1
                p1 = (b_hi >> bit) & 1
                p2 = (c_lo >> bit) & 1
                p3 = (c_hi >> bit) & 1
                row.append(p0 | (p1 << 1) | (p2 << 2) | (p3 << 3))
        px.append(row)
    return px

if __name__ == '__main__':
    if sys.argv[1] == 'census':
        for lsb in (True, False):
            for swap in (True, False):
                for N in (0x1080, 0x1160, 0x1150):
                    px = glyph(N, lsb, swap)
                    cnt = Counter(c for r in px for c in r)
                    print('lsb=%-5s swap=%-5s N=%04X top=%s' %
                          (lsb, swap, N, cnt.most_common(4)))
    else:
        lsb = 'msb' not in sys.argv
        swap = 'swap' in sys.argv
        for a in sys.argv[1:]:
            if a in ('lsb', 'msb', 'swap'):
                continue
            N = int(a, 16)
            px = glyph(N, lsb, swap)
            cnt = Counter(c for r in px for c in r)
            bg, ink = cnt.most_common(2)[0][0], cnt.most_common(2)[1][0]
            m = {bg: '.', ink: '#'}
            print('--- glyph %04X  bg=%d ink=%d ---' % (N, bg, ink))
            for row in px:
                print(''.join(m.get(c, '?') for c in row))
