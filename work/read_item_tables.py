"""Reads the four real item/weapon drop tables from ROM."""

import struct

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()

print('=== 道具随机表 @04E9CE (前 3 类 × 32 项) ===')
for cat in range(3):
    row = mem[0x4E9CE + cat * 32:0x4E9CE + cat * 32 + 32]
    print('类 %d: %s' % (cat, ' '.join('%02X' % b for b in row)))

print('\n=== 道具回退表 @04EA2E (32 项) ===')
print(' '.join('%02X' % b for b in mem[0x4EA2E:0x4EA2E + 32]))

print('\n=== 武器随机表 @04EABC (前 2 类 × 32 项) ===')
for cat in range(2):
    row = mem[0x4EABC + cat * 32:0x4EABC + cat * 32 + 32]
    print('类 %d: %s' % (cat, ' '.join('%02X' % b for b in row)))

print('\n=== 武器参数表 @04EB1C ([ObjId, OBJ22] × N) ===')
for i in range(12):
    oid, p = struct.unpack_from('>HH', mem, 0x4EB1C + i * 4)
    if oid == 0 and p == 0:
        break
    print('武器%2d: ObjId=%04X 参数=%04X' % (i, oid, p))
