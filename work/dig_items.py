"""A) Reads the full attack parameter table @0x6DB44; B) finds the item/food system."""

import glob
import re
import struct

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
BASE = 0x6DB44
NAMES = {0x00: '拳1', 0x10: '拳2', 0x20: '拳3', 0x30: '跳踢(静)', 0x40: '跳踢(移)',
         0x60: '必杀段1', 0x70: '必杀段2', 0x80: '必杀段3', 0x170: '冲撞'}

print('=== 攻击参数表 @06DB44 (AtkType → [随机对long][基数w][击退w][事件w]) ===')
for off in range(0, 0x190, 10):
    atk = BASE + off
    rand, base_d, kb, ev = struct.unpack_from('>IHHH', mem, atk)
    if rand == 0 and base_d == 0 and kb == 0 and ev == 0 and off > 0x90:
        # likely past the real entries for players; keep scanning a bit anyway
        pass
    name = NAMES.get(off, '')
    lo, hi = rand & 0xFFFF, rand >> 16
    print('+%03X %-8s 随机[%04X|%04X] 基数=%3d 击退=%04X 事件=%04X'
          % (off, name, hi, lo, base_d, kb, ev))

SRC = r'G:\wof\wt1\wof_cs\src'
print('\n=== 物品系统关键词 ===')
for p in glob.glob(SRC + r'\**\*.cs', recursive=True):
    t = open(p, encoding='utf-8', errors='replace').read()
    for kw in ('食物', '回复', '加血', '烤鸡', '包子', '武器对象_可能', '宝箱', '掉落',
               '拾取初始化', '地面物'):
        n = t.count(kw)
        if n:
            print('  %-34s %-8s %d' % (p.split('\\')[-1][:30], kw, n))
