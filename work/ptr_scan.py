# -*- coding: utf-8 -*-
"""扫描 program.bin 中指向各文本区的 32 位绝对指针, 定位引用代码。"""
import struct

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()

zones = {
    'A_0AA30_select': (0x00AA00, 0x00AD00),
    'B_00CE10': (0x00CE00, 0x00CF00),
    'C_0DAE8_story': (0x00DA00, 0x00EF00),
    'D_56BB4_story': (0x056B00, 0x057100),
    'E_E7FE2_table': (0x00E7F00, 0x00E8800),
    'F_E219E_vnames': (0x00E2100, 0x00E2700),
    'G_014162': (0x014100, 0x014200),
}

hits = {k: [] for k in zones}
n = len(data) - 3
for p in range(0, n, 2):
    v = (data[p] << 24) | (data[p + 1] << 16) | (data[p + 2] << 8) | data[p + 3]
    if not (0x400 <= v < 0x100000):
        continue
    for k, (lo, hi) in zones.items():
        if lo <= v < hi:
            hits[k].append((p, v))

for k, lst in hits.items():
    print('%-16s %d 指针' % (k, len(lst)))
    for p, v in lst[:12]:
        print('    代码@%06X -> %06X' % (p, v))
