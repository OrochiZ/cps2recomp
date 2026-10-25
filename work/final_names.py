# -*- coding: utf-8 -*-
"""最终: 读 ObjId3武器参数表 @0x22522 (7项x16B) + ObjId2表 @0x22394 (8项) 全量,
与名牌表 nid 对上, 输出完整武器/道具命名。"""
import struct, sys
sys.stdout.reconfigure(encoding='utf-8')

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
def rw(a): return struct.unpack('>H', data[a:a + 2])[0]

# 名牌表 nid -> (icon, name) — 从 parse_names 结果手工核对过的段
NAMES = {
    0x1E: 'HAMMER', 0x1F: 'IRON HAMMER / MACE', 0x20: 'UNI TONKACHI',
    0x22: 'SEIRYU-TOU', 0x23: 'DAI-ENGETSU-TOU', 0x24: 'SUI...', 0x25: 'DORYU',
    0x26: 'SEIKOU', 0x27: 'ITEN', 0x28: 'SHICHISEI', 0x29: 'EXCALIBUR',
    0x2A: 'BATTLE AXE', 0x2B: 'AXE', 0x2C: 'MURAMASA', 0x2D: 'MASAMUNE',
    0x2E: 'MURASAME', 0x2F: 'KOTETSU', 0x30: 'KIKUICHIMONJI', 0x31: 'HIRYU',
    0x32: 'MASAKUNI', 0x33: 'SAMURAI SWORD', 0x35: 'AIKUCHI', 0x36: 'KNIFE',
    0x38: 'SWORD', 0x39: 'KUSANAGI SWORD / RITEN NO YARI',
    0x5D: 'ROAST PORK', 0x5E: 'PEKING DUCK', 0x5F: 'LOBSTER', 0x60: 'FISH',
    0x61: 'MEAT BUN', 0x62: 'TREASURE', 0x63: 'TREASURE', 0x64: 'GOLD COIN',
    0x65: 'BOOK', 0x66: 'SCROLL', 0x67: 'DORA', 0x68: 'MEAT BUN',
    0x69: 'CHICKEN', 0x6A: 'BARBECUE', 0x6B: 'GOLD MEDAL', 0x6C: 'SWITCH',
    0x6D: 'WOOD DOLL', 0x6E: 'BIRD',
    0x00: 'KAN-U', 0x01: 'CHOU-HI', 0x02: 'CHOU-UN', 0x03: 'KOU-CHUU',
    0x04: 'GI-EN', 0x06: 'CHOU-RYOU', 0x08: 'KYO-CHO', 0x09: 'KAKOU-TON',
    0x0C: 'SOU-SOU', 0x0D: 'RI-TEN', 0x1D: 'RYO-FU', 0x1A: "JUN'U-DOU",
}

print('== ObjId2 道具资料表 @0x22394 (subtype -> NameId/OBJ26) ==')
for s in range(8):
    rec = 0x22394 + s * 16
    nid = rw(rec) >> 1
    print('  subtype %d: NameId=%04X -> %-16s OBJ26=%04X' %
          (s, rw(rec), NAMES.get(nid, '?%02X' % nid), rw(rec + 2)))

print()
print('== ObjId3 武器参数表 @0x22522 (7项) ==')
for s in range(7):
    rec = 0x22522 + s * 16
    nid = rw(rec) >> 1
    print('  项 %d: NameId=%04X -> %-16s OBJ7A=%04X A2=%06X' %
          (s, rw(rec), NAMES.get(nid, '?%02X' % nid), rw(rec + 2), rw(rec + 4) << 8))

print()
print('== 武器掉落表 0x4EB1C 8项 [ObjId, subtype] 复核 ==')
for s in range(8):
    rec = 0x4EB1C + s * 4
    print('  项 %d: ObjId=%02X subtype=%02X' % (s, data[rec], data[rec + 2]))
