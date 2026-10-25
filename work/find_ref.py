# -*- coding: utf-8 -*-
"""找 木棍/匕首/銅錘/落日/蝦/正宗 等码的引用位置 (脚本+全ROM词级)"""
import struct, re

src = open(r'G:\EmuSrc\cps2recomp\work\wofj\tile_scripts.txt', encoding='utf-8').read()
L = src.splitlines()
names = {'D15C': '木', 'D15E': '棍', 'D158': '漢?', 'D150': '正?', 'D152': '宗?',
         'D4C4': '匕', 'D4C6': '首', 'D8A0': '銅', 'D8A2': '錘', 'D8A4': '落',
         'D8A6': '日', 'D680': '蝦', 'D8A8': '?8A8', 'D8AA': '?8AA', 'D8AC': '?8AC'}
for pat, nm in names.items():
    hits = [l for l in L if pat in l]
    print('script %-5s(%s): %d 处' % (pat, nm, len(hits)))
    for h in hits[:4]:
        print('    ', h.strip()[:120])

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
n = len(data) // 2
words = struct.unpack('>%dH' % n, data[:n * 2])
print()
for target in (0xD15C, 0xD15E, 0xD8A0, 0xD8A2, 0xD8A4, 0xD8A6, 0xD680, 0xD4C4, 0xD4C6):
    idx = [i for i in range(n) if words[i] == target]
    print('ROM word %-6s: %s' % (hex(target), ' '.join(hex(i * 2) for i in idx[:8])))
