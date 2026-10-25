# -*- coding: utf-8 -*-
"""从 wof.zip 的 tk2_gfx1..8 渲染 CPS1 滚动层 8x8 tile 为 ASCII art,
验证文本码表(D020=空格, D160+数字, D880+CONTINUE, D080+五虎...)的解码假设。
两种候选平面布局:
  quarter: 平面p在区域 1/4 分段 p*0x100000, tile内每平面8字节
  tileil:  每tile 32字节, 平面p在 tile偏移 p*8
"""
import zipfile

z = zipfile.ZipFile(r'G:\game\mame32\roms\wof.zip')
gfx = b''.join(z.read(f'tk2_gfx{i}.rom') for i in range(1, 9))
assert len(gfx) == 0x400000

def tile8(n, mode):
    out = []
    for y in range(8):
        row = ''
        for x in range(8):
            b = 0
            for p in range(4):
                off = (p * 0x100000 + n * 8 + y) if mode == 'quarter' else (n * 32 + p * 8 + y)
                bit = (gfx[off] >> (7 - x)) & 1
                b |= bit << p
            row += ' .:*#@'[min(b, 5)]
        out.append(row)
    return out

def show(ids, mode):
    print(f'--- mode={mode} ---')
    arts = [tile8(i & 0x7FFF, mode) for i in ids]
    hdr = '  '.join('%04X   ' % i for i in ids)
    print(hdr)
    for y in range(8):
        print('  '.join(a[y] for a in arts))

# 候选: 0x20(空格?) 0x160-0x163(数字?) 0x88C(CONTINUE区) 0x80(五?)
ids = [0x020, 0x160, 0x161, 0x162, 0x163, 0x88C, 0x88D, 0x080, 0x082]
for mode in ('quarter', 'tileil'):
    show(ids, mode)
