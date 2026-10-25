# -*- coding: utf-8 -*-
"""提取 wofj program.bin 全部文本串 (16位大端 tile 码, D000-D9FF),
统计码频, 输出分段串列表, 供与字库页截图对映。"""
import struct
from collections import Counter

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
n = len(data) // 2
words = struct.unpack('>%dH' % n, data[:n * 2])

LO, HI = 0xD000, 0xD9FF

def is_txt(w):
    return LO <= w <= HI

# 分段: 连续文本词 run (允许中间夹杂最多1个非文本词? 先不允许)
runs = []
cur_s = None
for idx in range(n):
    if is_txt(words[idx]):
        if cur_s is None:
            cur_s = idx
    else:
        if cur_s is not None:
            if idx - cur_s >= 4:
                runs.append((cur_s, idx))
            cur_s = None
if cur_s is not None and n - cur_s >= 4:
    runs.append((cur_s, n))

print('total runs:', len(runs))
freq = Counter()
for s, e in runs:
    for i in range(s, e):
        freq[words[i]] += 1
print('distinct codes:', len(freq))
print('top30:', ' '.join('%04X:%d' % (w, c) for w, c in freq.most_common(30)))

# 按地址分段输出 (前80条)
for s, e in runs[:80]:
    addr = s * 2
    seg = [words[i] for i in range(s, e)]
    print('@%06X len=%d: %s' % (addr, e - s, ' '.join('%04X' % w for w in seg[:40]) + ('...' if e - s > 40 else '')))

# 疑似控制码: 非常高频且低字节小的
print()
print('codes with low byte < 0x20:', sorted([(hex(w), c) for w, c in freq.items() if (w & 0xFF) < 0x20], key=lambda x: -x[1])[:20])
