# -*- coding: utf-8 -*-
"""解析 wofj 贴图脚本表 @0x693FC (118项): {行,列,属性,次数,tile...}。
输出每个脚本的命令流(坐标+码序列), 供码表解码成带版式的全文。"""
import struct

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()

def rb(a): return data[a]
def rw(a): return struct.unpack('>H', data[a:a + 2])[0]
def rws(a): return struct.unpack('>h', data[a:a + 2])[0]

BASE = 0x693FC
N = 118
print('table first word (size hint):', hex(rw(BASE)))

scripts = []
for i in range(N):
    rel = rws(BASE + i * 2)
    scripts.append((i, (BASE + rel) & 0xFFFFFFFF))

def walk(a1):
    cmds = []
    for guard in range(4096):
        row = rb(a1)
        a1 += 1
        if row & 0x80:
            return cmds, a1
        col = rb(a1); a1 += 1
        d1 = (col & 0x7F) - 0x800 if col & 0x80 else col
        attr = rw(a1); a1 += 2
        d6 = rw(a1); a1 += 2
        cnt = d6 + 1
        if cnt > 4096:
            raise ValueError('bad count @%06X' % a1)
        tiles = [rw(a1 + 2 * k) for k in range(cnt)]
        a1 += 2 * cnt
        cmds.append(dict(row=row, col=d1, attr=attr, cnt=cnt, tiles=tiles))
    raise ValueError('no terminator')

out = []
for idx, start in scripts:
    try:
        cmds, end = walk(start)
    except Exception as e:
        out.append('### idx=%02X start=%06X ERROR %s' % (idx, start, e))
        continue
    out.append('=== idx=%02X start=%06X end=%06X cmds=%d' % (idx, start, end, len(cmds)))
    for c in cmds:
        ts = ' '.join('%04X' % t for t in c['tiles'][:48])
        if c['cnt'] > 48:
            ts += ' ...(%d)' % c['cnt']
        out.append('  r=%02X c=%+d attr=%04X n=%d | %s' %
                   (c['row'], c['col'], c['attr'], c['cnt'], ts))
open(r'G:\EmuSrc\cps2recomp\work\wofj\tile_scripts.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('scripts parsed ->', r'G:\EmuSrc\cps2recomp\work\wofj\tile_scripts.txt')
print('\n'.join(out[:60]))
