# -*- coding: utf-8 -*-
"""wofj 汉字码表精确渲染 (MAME 布局):
- 4 片 ROM 64位交织: tile T 行 Y -> 块 B=16T+Y; ROM Rk 字节 [2B,2B+1]
- 16x16 glyph (码 N 偶数) = tile N,N+1 (上) + N+8,N+9 (下)
- 左半: p0=R1[2B+1] p1=R1[2B] p2=R0[2B+1] p3=R0[2B]; 右半: R3/R2
- byte 内像素 j = bit(7-j)
"""
import zipfile, sys
from PIL import Image, ImageDraw

z = zipfile.ZipFile(r'G:\game\mame32\roms\wof.zip')
roms = [z.read(f'tk2_gfx{i}.rom') for i in range(1, 9)]
roms2 = roms[4:8]   # 码 0x2000+ 用 gfx5-8? 先只用 1-4 (码<0x2000, 块<0x20000, 字<0x40000 ✓)

def half_pixels(romL, romH, B):
    """返回 8 个像素的色号列表 (一行的左或右半). romL=R1(p0,p1) romH=R0(p2,p3)"""
    b_lo, b_hi = romL[2 * B], romL[2 * B + 1]   # p1, p0
    c_lo, c_hi = romH[2 * B], romH[2 * B + 1]   # p3, p2
    row = []
    for j in range(8):
        bit = 7 - j
        p0 = (b_lo >> bit) & 1   # plane0
        p1 = (b_hi >> bit) & 1
        p2 = (c_lo >> bit) & 1
        p3 = (c_hi >> bit) & 1
        row.append(p0 | (p1 << 1) | (p2 << 2) | (p3 << 3))
    return row

def glyph(N, swap=False):
    """16x16 色号矩阵, N=偶数 glyph 码"""
    if N & 1: N &= ~1
    px = []
    for y in range(16):
        T = N if y < 8 else N + 8          # 上排 TL 行, 下排 BL
        B = 16 * T + (y & 7)
        if swap:
            left = half_pixels(roms[0], roms[1], B)   # R0 当 (p0,p1)
            right = half_pixels(roms[2], roms[3], B)
        else:
            left = half_pixels(roms[1], roms[0], B)   # R1=(p0,p1) R0=(p2,p3)
            right = half_pixels(roms[3], roms[2], B)
        px.append(left + right)
    return px

def show_ascii(N, swap=False, ink=lambda c: c != 0):
    px = glyph(N, swap)
    print(f'--- glyph 0x{N:03X} ---')
    for r in px:
        print(''.join('#' if ink(c) else '.' for c in r))

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'ascii'
    if mode == 'ascii':
        # 锚点: 0x080=五, 0x160-0x16E=数字1-8, 0x88A?='C'
        for N in [0x080, 0x160, 0x162, 0x16C, 0x88A & 0xFFFE]:
            for sw in (False, True):
                show_ascii(N, sw)
    elif mode == 'sheet':
        # 指定 glyph 行 (r) 生成 PNG 码表页
        rows = [int(x, 16) for x in sys.argv[2].split(',')]
        SC = 4
        cols, W, H = 8, 16, 16
        pad, lab = 8, 14
        img = Image.new('RGB', (cols * (W * SC + pad) + pad,
                                len(rows) * (H * SC + pad + lab) + pad), (32, 32, 32))
        dr = ImageDraw.Draw(img)
        PAL = [(0, 0, 0), (255, 255, 255), (255, 80, 80), (255, 200, 60),
               (60, 220, 60), (80, 160, 255), (255, 120, 255), (60, 60, 60)]
        for ri, r in enumerate(rows):
            for i in range(cols):
                N = 0x10 * r + 2 * i
                px = glyph(N)
                x0 = pad + i * (W * SC + pad)
                y0 = pad + ri * (H * SC + pad + lab)
                dr.text((x0, y0), '%03X' % N, fill=(0, 255, 0))
                for y in range(H):
                    for x in range(W):
                        c = px[y][x] & 7
                        if px[y][x] or True:
                            dr.rectangle([x0 + x * SC, y0 + lab + y * SC,
                                          x0 + x * SC + SC - 1, y0 + lab + y * SC + SC - 1],
                                         fill=PAL[c] if c else (12, 12, 12))
        out = sys.argv[3] if len(sys.argv) > 3 else r'G:\EmuSrc\cps2recomp\work\wofj\font_sheet.png'
        img.save(out)
        print('saved', out, img.size)
