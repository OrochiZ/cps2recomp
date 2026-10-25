# -*- coding: utf-8 -*-
"""按高位字节族(0x80-0xFF)扫描词游程, 找出所有文本块及其属性族。
锚点: 五虎大將軍 = 6 连续 stride-2 词, 低12位 080,082,..,08A, 高位任意。"""
import struct
from collections import Counter

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
n = len(data) // 2
words = struct.unpack('>%dH' % n, data[:n * 2])

# 1) 高位族统计 (词值分布)
fam = Counter(w >> 12 for w in words if (w >> 12) >= 8)
print('high-nibble families:', {hex(k): v for k, v in sorted(fam.items())})

# 2) stride-2 锚点: 低12位 0x080..0x08A 连续6个
anch = []
for i in range(n - 6):
    ok = all((words[i + k] & 0xFFF) == 0x080 + 2 * k for k in range(6))
    if ok and len({words[i + k] >> 12 for k in range(6)}) == 1:
        anch.append((i, words[i] >> 12))
print('anchor (low12=080..08A stride2, same family):',
      [(hex(a * 2), hex(f)) for a, f in anch[:20]])

# 3) 每族游程统计: 连续 >=8 个同族词
for F in range(8, 16):
    runs, s = [], None
    for i in range(n):
        if (words[i] >> 12) == F:
            if s is None:
                s = i
        else:
            if s is not None and i - s >= 8:
                runs.append((s, i))
            s = None
    if runs:
        tot = sum(e - s for s, e in runs)
        print('family %X: %d runs, %d words, first: %s' %
              (F, len(runs), tot, ['%06X:%d' % (s * 2, e - s) for s, e in runs[:6]]))
