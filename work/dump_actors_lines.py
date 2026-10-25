# -*- coding: utf-8 -*-
"""开场演员表 dump (0x5C00-0x5D20) + 台词行解码 (0x56BB4..0x57260 runs)"""
import struct, sys
sys.stdout.reconfigure(encoding='utf-8')

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
def rb(a): return data[a]
def rw(a): return struct.unpack('>H', data[a:a + 2])[0]
def rws(a): return struct.unpack('>h', data[a:a + 2])[0]

print('====== 开场演员区 0x5BFC-0x5D24 原始字节 ======')
for off in range(0x5BFC, 0x5D24, 16):
    print('  %06X: %s   |%s|' % (off,
        ' '.join('%02X' % b for b in data[off:off + 16]),
        ''.join(chr(b) if 32 <= b < 127 else '.' for b in data[off:off + 16])))

M = {0x20: ' ', 0x80: '五', 0x82: '虎', 0x84: '大', 0x86: '將', 0x88: '軍', 0x8A: '黃',
     0x8C: '忠', 0x90: '長', 0x92: '山', 0x94: '趙', 0x96: '子', 0x98: '龍',
     0xA0: '關', 0xA2: '興', 0xA4: '張', 0xA6: '苞', 0xB0: '魏', 0xB2: '延',
     0xC0: '馬', 0xC2: '超', 0xD0: '劉', 0xD2: '備', 0xD4: '關', 0xD6: '羽',
     0xD8: '張', 0xDA: '飛', 0xE0: '大', 0xE2: '意', 0xE4: '失', 0xE6: '荊',
     0xE8: '州', 0xF0: '白', 0xF2: '帝', 0xF4: '城',
     0x150: '正', 0x152: '宗', 0x154: '文', 0x156: '字', 0x158: '漢', 0x15C: '木', 0x15E: '棍',
     0x160: '1', 0x162: '2', 0x164: '3', 0x166: '4', 0x168: '5', 0x16A: '6', 0x16C: '7', 0x16E: '8', 0x170: '9',
     0x580: '呂', 0x582: '布',
     0x680: '蝦', 0x6A0: '風', 0x6A2: '調', 0x6A4: '羽', 0x6A6: '張', 0x6A8: '蘆',
     0x6AA: '追', 0x6AC: '徐', 0x6AE: '昇',
     0x780: '新', 0x782: '野', 0x784: '城', 0x786: '迎', 0x788: '備', 0x78A: '械',
     0x78C: '曹', 0x78E: '軍',
     0x790: '何', 0x792: '安', 0x794: '心', 0x796: '作', 0x798: '戰', 0x79A: '武',
     0x79C: '行', 0x79E: '遜',
     0x8A0: '銅', 0x8A2: '錘', 0x8A4: '落', 0x8A6: '日'}

def dec(t):
    if t == 0xD020:
        return ' '
    if t & 0x8000 == 0:
        return ''
    return M.get(t & 0xFFF, '')

def line_at(a):
    """0A82 头段: attr, count-1, tiles... -> (end, tiles)"""
    cnt = rw(a + 2) + 1
    ts = [rw(a + 4 + 2 * k) for k in range(cnt)]
    return a + 4 + 2 * cnt, ts

print()
print('====== 台词行 (从消息表逐条 0A82 段落) ======')
# sel=0F 的行 @0x5721C; C# 实证 id=0x19 -> 0x570E6; 逐个扫描 0x56BB4..0x57260 的 run
n = len(data) // 2
words = struct.unpack('>%dH' % n, data[:n * 2])
runs, s = [], None
for i in range(0x56BB4 // 2, 0x57300 // 2):
    w = words[i]
    if 0xD000 <= w <= 0xDFFF:
        if s is None:
            s = i
    else:
        if s is not None and i - s >= 4:
            runs.append((s, i))
        s = None
for a, b in runs:
    ts = [words[i] for i in range(a, b)]
    txt = ''.join(dec(t) for t in ts)
    print('  %06X n=%2d %s' % (a * 2, b - a, txt if txt.strip() else '(空白/擦除段)'))
