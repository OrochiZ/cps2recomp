"""Dumps the 4 down-up-punch substates (physics + stream switches)."""

import re

t = open(r'G:\wof\wt1\wof_cs\src\Cps1PlayerLogic.cs', encoding='utf-8', errors='replace').read()
out = open(r'G:\EmuSrc\cps2recomp\work\special2.txt', 'w', encoding='utf-8')


def method_body(name):
    m = re.search(r'(?:public|private|internal|protected)[^\n]*\b' + re.escape(name) + r'\s*\(', t)
    if not m:
        return '// NOT FOUND: ' + name
    start = t.rfind('\n', 0, m.start())
    depth, i = 0, t.find('{', m.start())
    while i < len(t):
        if t[i] == '{':
            depth += 1
        elif t[i] == '}':
            depth -= 1
            if depth == 0:
                return t[start:i + 1]
        i += 1
    return '// UNTERMINATED'


for name in ('关羽_下上拳D00初始化_可能对应ASM_1B0B6', '关羽_下上拳D02上升_可能对应ASM_1B11C',
             '关羽_下上拳D04下落_可能对应ASM_1B16E', '关羽_下上拳D06收尾_可能对应ASM_1B1D2'):
    body = method_body(name)
    out.write('\n===== %s (%d chars) =====\n%s\n' % (name, len(body), body))
    print('%s: %d' % (name.split('D')[0][-0:] + name.split('_')[-1], len(body)))
out.close()
