# -*- coding: utf-8 -*-
"""在 wofj program.bin 中搜索按字库顺序编码的文本串。
字库按正文首次出现顺序排列(tile D080=五...), 所以字符串表应为
顺序字节序列(可能+0x80 偏移, 可能带头部/终止符)。
锚点串: 五虎大將軍 => 00 01 02 03 04 (或 80 81 82 83 84)
"""
import struct, sys

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
print('size', hex(len(data)))

def find_all(pat, limit=200):
    res, start = [], 0
    while True:
        i = data.find(pat, start)
        if i < 0:
            break
        res.append(i)
        start = i + 1
        if len(res) >= limit:
            break
    return res

print('== word BE D080,D081,D082,D083,D084:',
      [hex(x) for x in find_all(b''.join(struct.pack('>H', 0xD080 + i) for i in range(5)))])

# 字节序列锚点: 00..04 与 80..84 (五虎大將軍)
for name, pat in [('00-04', bytes(range(0, 5))), ('80-84', bytes(range(0x80, 0x85)))]:
    hits = find_all(pat)
    print(f'== byte {name}: {len(hits)} hits:', [hex(x) for x in hits[:30]])
    for h in hits[:30]:
        ctx = data[h:h + 48]
        print(f'   @{h:06X}: ' + ' '.join(f'{b:02X}' for b in ctx))

# 也检查 word LE
print('== word LE D080..D084:',
      [hex(x) for x in find_all(b''.join(struct.pack('<H', 0xD080 + i) for i in range(5)))])

# 检查 0xD0xx 词的总体分布: 统计大端词落在 D080-D2FF 的长游程
runs = []
i = 0
n = len(data) // 2
words = struct.unpack('>%dH' % n, data[:n * 2])
cur = None
for idx in range(n):
    w = words[idx]
    if 0xD000 <= w <= 0xD3FF:
        if cur is None:
            cur = [idx, idx]
        else:
            cur[1] = idx
    else:
        if cur and cur[1] - cur[0] >= 7:
            runs.append(tuple(cur) + (cur[1] - cur[0] + 1,))
        cur = None
if cur and cur[1] - cur[0] >= 7:
    runs.append(tuple(cur) + (cur[1] - cur[0] + 1,))
print('== word-runs in D000-D3FF (len>=8):', len(runs))
for s, e, ln in runs[:40]:
    print(f'   @{s*2:06X}..{e*2:06X} len={ln}: ' +
          ' '.join('%04X' % words[i] for i in range(s, min(e + 1, s + 24))))
