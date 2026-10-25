"""Re-reads the attack table with 0x10 strides + dumps Cps1Item.cs structure."""

import re
import struct

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
BASE = 0x6DB44
NAMES = {0x00: '拳1', 0x10: '拳2', 0x20: '拳3', 0x30: '跳踢静', 0x40: '跳踢移',
         0x60: '必杀1', 0x70: '必杀2', 0x80: '必杀3', 0x170: '冲撞'}
print('=== 攻击参数表 @06DB44 (0x10 步进) ===')
for off in range(0, 0x180, 0x10):
    rand, base_d, kb, ev, tail = struct.unpack_from('>IHHHH', mem, BASE + off)
    lo, hi = rand & 0xFFFF, rand >> 16
    print('+%03X %-6s 随机[%04X|%04X] 基=%3d 击退=%04X 事件=%04X 尾=%04X'
          % (off, NAMES.get(off, ''), hi, lo, base_d, kb, ev, tail))

print('\n=== Cps1Item.cs ===')
t = open(r'G:\wof\wt1\wof_cs\src\Cps1Item.cs', encoding='utf-8', errors='replace').read()
print('size: %d' % len(t))
print(t[:3000])
