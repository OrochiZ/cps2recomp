"""Dumps the down-up punch special: entry (进入下上拳_1AE7C) and the C=0E state machine."""

import re

t = open(r'G:\wof\wt1\wof_cs\src\Cps1PlayerLogic.cs', encoding='utf-8', errors='replace').read()
out = open(r'G:\EmuSrc\cps2recomp\work\special.txt', 'w', encoding='utf-8')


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


for name in ('关羽_进入下上拳_可能对应ASM_1AE7C', '关羽_A02B00C0E_必杀_1B0A2'):
    body = method_body(name)
    out.write('\n===== %s (%d chars) =====\n%s\n' % (name, len(body), body))
    print('%s: %d chars' % (name, len(body)))
out.close()
