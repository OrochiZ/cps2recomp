# -*- coding: utf-8 -*-
"""dump 8x8 tile 原始字节, 找行/平面交织规律。
观察区: 0x160-0x171 (OCR: 数字1-8行), 0x4A0区(箭头)"""
import zipfile

z = zipfile.ZipFile(r'G:\game\mame32\roms\wof.zip')
gfx = b''.join(z.read(f'tk2_gfx{i}.rom') for i in range(1, 9))

def bits(b):
    return ''.join('1' if b >> (7 - i) & 1 else '.' for i in range(8))

# 数字行 glyph 0x160: TL=0x160..0x161, BL=0x170..0x171
# 打印 4 个平面 bank 各自 n*8 处 16 tile 的字节
for n in (0x160, 0x161, 0x170, 0x171):
    print('=== tile %04X ===' % n)
    for p in range(4):
        base = p * 0x100000 + n * 8
        d = gfx[base:base + 8]
        print('  plane%d @%06X: %s' % (p, base, ' '.join('%02X' % x for x in d)))
        for y in range(8):
            print('      %s' % bits(d[y]))

# 也看看 +0x80000 处 (gfx2) 同 n 是否有另一半
print()
print('=== tile 0x160 plane0 双bank对照 ===')
for tag, base in [('gfx1', 0 * 0x100000 + 0x160 * 8), ('gfx2', 0x80000 + 0x160 * 8),
                  ('gfx5', 0x400000 + 0x160 * 8), ('gfx6', 0x480000 + 0x160 * 8)]:
    d = gfx[base:base + 8]
    print('  %s @%06X: %s' % (tag, base, ' '.join('%02X' % x for x in d)))
