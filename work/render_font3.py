# -*- coding: utf-8 -*-
"""wofj 汉字码表渲染 v3: 正确 word 序 R=[gfx1,gfx3,gfx2,gfx4] (码<0x2000).
glyph N(偶) = tile N,N+1 上排 + N+8,N+9 下排; tile T 行Y -> 块B=16T+Y,
ROM 字节 [2B,2B+1]; 左半 p0=R1lo p1=R1hi p2=R0lo p3=R0hi; 右半 R3/R2."""
import sys, zipfile
from collections import Counter

z = zipfile.ZipFile(r'G:\game\mame32\roms\wof.zip')
R = [z.read(f'tk2_gfx{i}.rom') for i in (1, 3, 2, 4)]

def half(romP01, romP23, B):
    b1, b0 = romP01[2 * B], romP01[2 * B + 1]     # p1, p0
    c3, c2 = romP23[2 * B], romP23[2 * B + 1]     # p3, p2
    out = []
    for j in range(8):
        bit = 7 - j
        out.append(((b0 >> bit) & 1) | (((b1 >> bit) & 1) << 1) |
                   (((c2 >> bit) & 1) << 2) | (((c3 >> bit) & 1) << 3))
    return out

def glyph(N):
    N &= ~1
    px = []
    for y in range(16):
        T = N if y < 8 else N + 8
        B = 16 * T + (y & 7)
        px.append(half(R[1], R[0], B) + half(R[3], R[2], B))
    return px

def show(N):
    px = glyph(N)
    cnt = Counter(c for row in px for c in row)
    bg, ink = [c for c, _ in cnt.most_common(2)] if len(cnt) >= 2 else (15, 3)
    m = {bg: '.', ink: '#'}
    print(f'--- glyph 0x{N:04X}  census={dict(cnt)} ---')
    for row in px:
        print(''.join(m.get(c, '?') for c in row))

if __name__ == '__main__':
    for a in sys.argv[1:]:
        show(int(a, 16))
