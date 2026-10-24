"""Dumps 出拳开始_1B412 (punch script addresses) and parses the jump/jump-kick/punch scripts."""

import re
import struct

t = open(r'G:\wof\wt1\wof_cs\src\Cps1PlayerLogic.cs', encoding='utf-8', errors='replace').read()
m = re.search(r'(?:public|private|internal|protected)[^\n]*出拳开始_1B412\s*\(', t)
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
print(t[start:i + 1])

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()


def parse_script(at, name, limit=40):
    print('\n--- %s @%06X ---' % (name, at))
    n = 0
    while n < limit:
        a6, data, dur = struct.unpack_from('>IIh', mem, at)
        beheld = struct.unpack_from('>H', mem, a6 - 2)[0]
        hurt, atk = struct.unpack_from('>HH', mem, a6 - 6)
        hr = struct.unpack_from('>hhhh', mem, 0xE4F02 + hurt)[:2] if hurt else None
        ar = struct.unpack_from('>hhhh', mem, 0xE4F02 + atk)[:2] if atk else None
        tail = 'dur=%d' % dur
        if dur < 0:
            jump = struct.unpack_from('>I', mem, at + 10)[0]
            tail = 'dur=%d(负) -> JUMP %06X%s' % (dur & 0x7FFF, jump,
                                                  ' (LOOP)' if jump == at else '')
        print('%2d. @%06X desc=%06X 状态=%08X %s | H=%04X%s A=%04X%s B=%04X'
              % (n, at, a6, data, tail, hurt, hr if hr else '', atk, ar if ar else '', beheld))
        if dur < 0:
            break
        at += 10
        n += 1


parse_script(0x70984, '跳跃 起跳/空中/落地')
parse_script(0x709BE, '跳跃踢')
