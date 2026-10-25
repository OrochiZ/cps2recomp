# -*- coding: utf-8 -*-
"""开场对白主脚本解析 (0x56BB0): 0A82 头段 + 0A6E 命令流; 续接记录 dump"""
import struct, sys
sys.stdout.reconfigure(encoding='utf-8')

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
def rb(a): return data[a]
def rw(a): return struct.unpack('>H', data[a:a + 2])[0]
def rws(a): return struct.unpack('>h', data[a:a + 2])[0]

M = {0x20: ' ', 0x80: '五', 0x82: '虎', 0x84: '大', 0x86: '將', 0x88: '軍', 0x8A: '黃',
     0x8C: '忠', 0x90: '長', 0x92: '山', 0x94: '趙', 0x96: '子', 0x98: '龍',
     0xA0: '關', 0xA2: '興', 0xA4: '張', 0xA6: '苞', 0xB0: '魏', 0xB2: '延',
     0xC0: '馬', 0xC2: '超', 0xD0: '劉', 0xD2: '備', 0xD4: '關', 0xD6: '羽',
     0xD8: '張', 0xDA: '飛', 0xE0: '大', 0xE2: '意', 0xE4: '失', 0xE6: '荊',
     0xE8: '州', 0xF0: '白', 0xF2: '帝', 0xF4: '城',
     0x150: '正', 0x152: '宗', 0x154: '文', 0x156: '字', 0x158: '漢', 0x15C: '木', 0x15E: '棍',
     0x160: '1', 0x162: '2', 0x164: '3', 0x166: '4', 0x168: '5', 0x16A: '6', 0x16C: '7', 0x16E: '8',
     0x170: '9',
     0x580: '呂', 0x582: '布',
     0x680: '蝦', 0x6A0: '風', 0x6A2: '調', 0x6A4: '羽', 0x6A6: '張', 0x6A8: '蘆',
     0x6AA: '追', 0x6AC: '徐', 0x6AE: '昇',
     0x780: '新', 0x782: '野', 0x784: '城', 0x786: '迎', 0x788: '備', 0x78A: '械',
     0x78C: '曹', 0x78E: '軍',
     0x790: '何', 0x792: '安', 0x794: '心', 0x796: '作', 0x798: '戰', 0x79A: '武',
     0x79C: '行', 0x79E: '遜',
     0x8A0: '銅', 0x8A2: '錘', 0x8A4: '落', 0x8A6: '日'}

def dec(tiles):
    out = []
    for t in tiles:
        if t == 0xD020:
            out.append(' ')
        elif t & 0x8000 == 0:
            out.append('[%04X]' % t)
        else:
            out.append(M.get(t & 0xFFF, '{%03X}' % (t & 0xFFF)))
    return ''.join(out)

print('====== 主脚本 @0x56BB0 (0A82头段) ======')
a = 0x56BB0
attr = rw(a); cnt = rw(a + 2) + 1
tiles = [rw(a + 4 + 2 * k) for k in range(cnt)]
a += 4 + 2 * cnt
print('attr=%04X n=%d: %s' % (attr, cnt, ' '.join('%04X' % t for t in tiles[:24])))

print()
print('====== 后续 0A6E 命令流 ======')
n = 0
while True:
    row = rb(a)
    if row & 0x80:
        print('  END(%02X) @%06X' % (row, a))
        break
    a += 1
    col = rb(a); a += 1
    d1 = (col & 0x7F) - 0x800 if col & 0x80 else col
    at = rw(a); a += 2
    c2 = rw(a) + 1; a += 2
    ts = [rw(a + 2 * k) for k in range(c2)]
    a += 2 * c2
    n += 1
    print('  #%02d r=%02X c=%+d attr=%04X n=%2d | %s' % (n, row, d1, at, c2, dec(ts)))
    if n > 60 or a > 0x58000:
        print('  ... (guard)')
        break

print()
print('====== 续接记录 (0x56A0C 表 -> 16 指针) ======')
for i in range(16):
    ent = 0x56A0C + 2 * i
    p = 0x56A0C + (rws(ent) & 0xFFFF)
    print('  sel=%02X -> %06X: %s' % (i, p, ' '.join('%02X' % b for b in data[p:p + 20])))
