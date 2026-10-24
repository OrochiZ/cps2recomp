"""Dumps the animation interpreter (加载动画帧_247C) and the idle script bytes."""

import re

SRC = r'G:\wof\wt1\wof_cs\src'
t = open(SRC + r'\Cps1Subs.cs', encoding='utf-8', errors='replace').read()
m = re.search(r'[^\n]*加载动画帧_247C[^\n]*\n', t)
start = t.rfind('\n', 0, m.start())
depth, i, end = 0, t.find('{', m.start()), None
while i < len(t):
    if t[i] == '{':
        depth += 1
    elif t[i] == '}':
        depth -= 1
        if depth == 0:
            end = i + 1
            break
    i += 1
body = t[start:end]
open(r'G:\EmuSrc\cps2recomp\work\anim_engine.txt', 'w', encoding='utf-8').write(body)
print('interpreter body: %d chars, %d lines' % (len(body), body.count('\n')))

# the idle script bytes in our assembled ROM
mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
at = 0x707FE
print('\nidle script @0707FE, first 64 bytes as words:')
for row in range(4):
    off = at + row * 16
    words = ' '.join('%04X' % int.from_bytes(mem[off + i:off + i + 2], 'big') for i in range(0, 16, 2))
    print('  %06X: %s' % (off, words))
