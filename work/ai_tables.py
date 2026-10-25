"""Reads the AI design tables: behavior dice table @0x6EE84, positioning tables."""

import collections
import struct

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()

# behavior table: index = difficulty(0..) + dice(0..31); value & 7 = ActStatA behavior
print('=== 行为表 @06EE84 (难度+dice → 行为 0-7) ===')
for base in (0, 0x20, 0x40, 0x60, 0x80):
    row = mem[0x6EE84 + base:0x6EE84 + base + 0x20]
    hist = collections.Counter(b & 7 for b in row)
    print('难度+%02X: 分布 %s' % (base, dict(sorted(hist.items()))))

# positioning side tables @0x4036 (8 bytes each, left/right)
print('\n=== 站位侧向选择表 @04036/@0403E ===')
print('左表:', ' '.join('%02X' % b for b in mem[0x4036:0x403E]))
print('右表:', ' '.join('%02X' % b for b in mem[0x403E:0x4046]))

# B0 word table @0x3F36, per ObjId 8 entries: dump a few common ids (0..8)
print('\n=== B0 站位偏置字表 @03F36 (每类敌人 8 项) ===')
for oid in range(0, 10):
    words = struct.unpack_from('>8h', mem, 0x3F36 + (oid << 3) * 2)
    print('ObjId %d: %s' % (oid, ' '.join('%+d' % w for w in words)))

# targeting table @0x3E62 already documented in C#; target word table @0x3E82
print('\n=== 目标玩家槽偏移 @03E82 ===', struct.unpack_from('>3H', mem, 0x3E82))
