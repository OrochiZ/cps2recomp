# -*- coding: utf-8 -*-
"""开场对白重建:
1) 消息表 0x56B06: 首 word 偏移 -> 台词主贴图脚本 (按 0A6E 命令格式解析)
2) 对话对象附加表 0x568EE / 续接指针表 0x56A0C 原始 dump"""
import struct, sys
sys.stdout.reconfigure(encoding='utf-8')

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
def rb(a): return data[a]
def rw(a): return struct.unpack('>H', data[a:a + 2])[0]
def rws(a): return struct.unpack('>h', data[a:a + 2])[0]

BASE = 0x56B06
rel = rws(BASE)
script = BASE + rel + 2
print('消息表 0x56B06 首 word = %+d -> 主脚本 @%06X' % (rel, script))

def parse_script(a1, limit_cmds=200):
    cmds = []
    a = a1
    for _ in range(limit_cmds):
        row = rb(a); a += 1
        if row & 0x80:
            cmds.append(('END', row))
            return cmds, a
        col = rb(a); a += 1
        d1 = (col & 0x7F) - 0x800 if col & 0x80 else col
        attr = rw(a); a += 2
        d6 = rw(a); a += 2
        cnt = d6 + 1
        tiles = [rw(a + 2 * k) for k in range(cnt)]
        a += 2 * cnt
        cmds.append(('r%02X c%+d attr=%04X n=%d' % (row, d1, attr, cnt), tiles))
    return cmds, a

cmds, end = parse_script(script)
print('主脚本命令数: %d, 结束于 %06X' % (len(cmds), end))
for tag, t in cmds:
    if tag == 'END':
        print('  END(%02X)' % t)
    else:
        ts = ' '.join('%04X' % x for x in t[:40])
        print('  %-24s | %s' % (tag, ts + ('...' if len(t) > 40 else '')))

print()
print('=== 附加表 0x568EE (前 0x120B) ===')
for off in range(0, 0x100, 16):
    a = 0x568EE + off
    print('  +%03X: %s' % (off, ' '.join('%02X' % b for b in data[a:a + 16])))
print()
print('=== 续接指针表 0x56A0C (word) ===')
ws = [rws(0x56A0C + 2 * i) for i in range(16)]
print('  ', ['%+d' % w for w in ws])
print('  绝对: ', ['%06X' % (0x56A0C + (w & 0xffff)) for w in ws])
