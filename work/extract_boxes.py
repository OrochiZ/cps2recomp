"""Reads the 9 stand/walk frames' box IDs and rectangles from ROM, and finds the
part-entry field decode in the sprite submitter."""

import re
import struct

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
BASE = 0xE4F02


def hitboxget(box_id):
    a = BASE + box_id
    return struct.unpack_from('>hhhh', mem, a)


frames = [('0 过渡/钉帧', 0x71542)] + [('{}'.format(i + 1), d) for i, d in enumerate(
    (0x71042, 0x7107E, 0x710BA, 0x710EE, 0x7112A, 0x71176, 0x711B2, 0x711EE))]
print('frame  desc    BeheldId HurtId AtkId   | hurt rect (valX radX valY radY) | atk rect')
for name, spr in frames:
    beheld = struct.unpack_from('>H', mem, spr - 2)[0]
    hurt, atk = struct.unpack_from('>HH', mem, spr - 6)
    hr = hitboxget(hurt) if hurt else None
    ar = hitboxget(atk) if atk else None
    print('%-8s %06X   %04X     %04X  %04X    | %-28s | %s'
          % (name, spr, beheld, hurt, atk, hr, ar))

# same rectangle for walk frame 1, spelled out
print('\nhurt rect frame1:', hitboxget(0x0008), '(valX, radX, valY, radY) @', hex(BASE + 8))

# where does the submitter read part entries? find field reads near Obj.Spr
t = open(r'G:\wof\wt1\wof_cs\src\Cps1ObjSpriteSubmitter.cs', encoding='utf-8', errors='replace').read()
print('\nsubmitter: %d bytes; searching part-entry decode...' % len(t))
for pat in (r'Spr\s*\+\s*\d', r'Obj\.Spr', r'Spr\s*-\s*\d', r'rw\(.*Spr', r'A6影子'):
    ms = list(re.finditer(pat, t))[:3]
    for m in ms:
        line = t[t.rfind('\n', 0, m.start()):t.find('\n', m.end())].strip()
        print('  %s -> %s' % (pat, line[:110]))
