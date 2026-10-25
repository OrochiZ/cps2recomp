# -*- coding: utf-8 -*-
"""dump 关键区域: 0xE2100-0xE2600 (步长0x100的D码表), 0xE8000-0xE8400 文本,
0x14100-0x14200, 0x7BC00-0x7BD00"""
import struct

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
n = len(data) // 2
words = struct.unpack('>%dH' % n, data[:n * 2])

def dump(a, b, label):
    print('==== %s (%06X-%06X) ====' % (label, a, b))
    for i in range(a // 2, b // 2):
        w = words[i]
        if 0xD100 <= w <= 0xD9FF and (w & 1) == 0:
            # 找同族连续段
            j = i
            seg = []
            while j < b // 2 and 0xD000 <= words[j] <= 0xDFFF:
                seg.append('%04X' % words[j])
                j += 1
            if len(seg) >= 1:
                print('  %06X: %s' % (i * 2, ' '.join(seg)))
                i = j

dump(0xE2100, 0xE2700, 'stride-0x100 D-word table')
dump(0xE7400, 0xE8A00, 'E7-E8A text runs')
dump(0x14100, 0x14300, '0x141xx runs')
dump(0x7BC00, 0x7BD00, 'D15E hit ctx')
