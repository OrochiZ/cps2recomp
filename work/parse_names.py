# -*- coding: utf-8 -*-
"""解析 ENEMY_HUD_PROFILE_TABLE @0xE7F02 (名称名牌表):
profile = {tile u16, attr u16, 附加块 u16*16 (0终止), 名字节流}
名字节: 低字节 ASCII (0xD0xx), 负值=分隔。"""
import struct

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()

def rw(a): return struct.unpack('>H', data[a:a + 2])[0]
def rws(a): return struct.unpack('>h', data[a:a + 2])[0]
def rb(a): return data[a]

BASE = 0xE7F02
# 先确定表大小: 偏移应是递增的; 按惯例 0x5E 项? 试探 0..0x7F
entries = []
for nid in range(0x00, 0x80):
    rel = rws(BASE + nid * 2)
    prof = BASE + rel
    if not (0x400 <= prof < 0x100000):
        break
    entries.append((nid, rel, prof))

# 表项到 profile 地址应单调且在数据区; 打印
print('entries discovered:', len(entries))
prev = 0
for nid, rel, prof in entries[:8]:
    print('  nid=%02X rel=%+d prof=%06X' % (nid, rel, prof))

out = []
for nid, rel, prof in entries:
    p = prof
    tile = rw(p); attr = rw(p + 2); p += 4
    blocks = []
    for i in range(16):
        b = rw(p)
        if b == 0:
            p += 2
            break
        blocks.append(b)
        p += 2
    # 名字节流: 读到 profile 数据自然结束 — 读 32 字节, FF=分隔(负)
    raw = data[p:p + 40]
    name_segs = []
    cur = []
    for by in raw:
        v = by - 256 if by >= 0x80 else by
        if v < 0:
            if cur:
                name_segs.append(bytes(cur))
                cur = []
            # 连续 FF? 结尾
            name_segs.append(None)
            if len(name_segs) > 3:
                break
        else:
            cur.append(by)
    if cur:
        name_segs.append(bytes(cur))
    txt = ' | '.join((s.decode('ascii', 'replace') if s else '-') for s in name_segs if True)
    blk = ','.join('%04X' % b for b in blocks)
    out.append('nid=%02X prof=%06X 头像=%04X attr=%04X 附加=[%s] 名=[%s]' %
               (nid, prof, tile, attr, blk, txt))
open(r'G:\EmuSrc\cps2recomp\work\wofj\name_profiles.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('\n'.join(out))
