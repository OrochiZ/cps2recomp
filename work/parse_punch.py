"""Dumps 按偏移表加载动画_2466, reads the punch offset table @0x70A2A, parses the 3 combo scripts."""

import re
import struct

t = open(r'G:\wof\wt1\wof_cs\src\Cps1Subs.cs', encoding='utf-8', errors='replace').read()
m = re.search(r'(?:public|private|internal|protected)[^\n]*按偏移表加载动画_2466\s*\(', t)
start = t.rfind('\n', 0, m.start())
depth, i = 0, t.find('{', m.start())
while i < len(t):
    if t[i] == '{':
        depth += 1
    elif t[i] == '}':
        depth -= 1
        if depth == 0:
            break
    i += 1
print(t[start:i + 1][:1200])

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
BASE = 0xE4F02


def box(bid):
    if not bid:
        return None
    return struct.unpack_from('>hhhh', mem, BASE + bid)


def parse_script(at, name, limit=40):
    print('\n--- %s @%06X ---' % (name, at))
    n = 0
    while n < limit:
        a6, data, dur = struct.unpack_from('>IIh', mem, at)
        beheld = struct.unpack_from('>H', mem, a6 - 2)[0]
        hurt, atk = struct.unpack_from('>HH', mem, a6 - 6)
        tail = 'dur=%d' % dur
        if dur < 0:
            jump = struct.unpack_from('>I', mem, at + 10)[0]
            tail = 'dur=%d(负) -> JUMP %06X%s' % (dur & 0x7FFF, jump,
                                                  ' (LOOP)' if jump == at else '')
        print('%2d. @%06X desc=%06X 状态=%08X %s' % (n, at, a6, data, tail))
        print('      H=%04X %s A=%04X %s B=%04X'
              % (hurt, box(hurt), atk, box(atk), beheld))
        if dur < 0:
            break
        at += 10
        n += 1


print('\noffset table words at 070A2A:',
      ' '.join('%04X' % w for w in struct.unpack_from('>6H', mem, 0x70A2A)))
for lev in range(3):
    off = struct.unpack_from('>H', mem, 0x70A2A + lev * 2)[0]
    parse_script(0x70A2A + off, '拳 ComboLev=%d' % lev)
