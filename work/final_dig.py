"""Who calls the 0x1AD4A state machine, and what the enhanced sub-dispatch table changes
vs the normal one (the nested tables at 0x1AE04 / 0x1EEC6)."""

import os
import re
import struct

work = r'G:\EmuSrc\cps2recomp\work'
ch = open(os.path.join(work, 'wofch_program.bin'), 'rb').read()
jf = open(os.path.join(work, 'wofj', 'program.bin'), 'rb').read()


def find_calls(game, lst_path, target):
    out = []
    for l in open(lst_path, errors='replace'):
        m = re.match(r'[ >]([0-9A-F]{6})  (.*)', l.rstrip())
        if m and target in m.group(2):
            out.append((m.group(1), m.group(2).strip()))
    return out


print('callers/references of wofch 1AD4A:')
for a, t in find_calls('wofch', os.path.join(work, 'wofch', 'program.lst'), '1AD4A'):
    print('  %s  %s' % (a, t[:64]))
print('callers/references of wofj 2159C:')
for a, t in find_calls('wofj', os.path.join(work, 'wofj', 'program.lst'), '2159C'):
    print('  %s  %s' % (a, t[:64]))

# nested sub-dispatch tables: normal handler 0x1ADF6 uses $1AE04(pc,d0.w) (word offsets);
# enhanced handler 0x1EEB8 uses $1EEC6(pc,d0.w)
for tag, base, n in (('normal @1AE04', 0x1AE04, 10), ('enhanced @1EEC6', 0x1EEC6, 10)):
    print('\n%s table:' % tag)
    vals = []
    a = base
    while len(vals) < n:
        w = struct.unpack_from('>H', ch, a)[0]
        t = base + (w - 0x10000 if w >= 0x8000 else w)
        if t & 1 or not 0x400 <= t < 0x100000:
            break
        vals.append(t)
        a += 2
    print('  %d entries: %s' % (len(vals), ' '.join('%06X' % v for v in vals)))
