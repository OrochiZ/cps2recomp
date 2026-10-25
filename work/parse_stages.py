"""Walks all 14 stage scripts from @0x1066C and produces the command distribution."""

import collections
import struct

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()

LEN = {0x00: 4, 0x28: 4, 0x38: 4, 0x3C: 4, 0x40: 4,
       0x1C: 6, 0x30: 6, 0x20: 10, 0x44: 10, 0x50: 12,
       0x04: 14, 0x08: 14, 0x0C: 14, 0x10: 14, 0x14: 14, 0x18: 14, 0x24: 14,
       0x2C: 14, 0x46: 14, 0x34: 16, 0x48: 16, 0x4C: 16, 0x47: 7, 0x54: 18}
NAME = {0x00: '填充', 0x04: '通用敌', 0x08: '10型对象', 0x0C: '14型对象',
        0x10: 'OBJ02', 0x14: '18型', 0x18: '1C型', 0x1C: '关卡掩码', 0x20: '关卡字段',
        0x24: '通用对象', 0x28: '★动态难度', 0x2C: '条件敌', 0x30: '滚动区间',
        0x34: '条件10型', 0x38: '特殊标志', 0x3C: '波次控制', 0x40: '场景色板',
        0x44: 'Type44', 0x46: '武器', 0x47: '宝箱', 0x48: '扩展条件敌',
        0x4C: 'Type4C敌', 0x50: '池3短', 0x54: '池3长'}

base = 0x1066C
print('场景 | 命令数 | 字节 | 构成 (次数×命令)')
for scene in range(14):
    ptr = struct.unpack_from('>I', mem, base + scene * 4)[0]
    at, n, hist = ptr, 0, collections.Counter()
    while n < 600 and 0x60000 <= at < 0x70000:
        typ = mem[at]
        if typ not in LEN:
            break
        hist[typ] += 1
        at += LEN[typ]
        n += 1
    body = ', '.join('%d×%s' % (c, NAME.get(t, '%02X' % t)) for t, c in
                     sorted(hist.items(), key=lambda kv: -kv[1]) if t != 0)
    print('%2d @%06X | %3d | %4d | %s' % (scene, ptr, n, at - ptr, body if body else '(空/FF)'))
