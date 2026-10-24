"""Dumps the jump (浮空_1B20A) and punch (出拳_1B400) state machines from the fact layer."""

import re

t = open(r'G:\wof\wt1\wof_cs\src\Cps1PlayerLogic.cs', encoding='utf-8', errors='replace').read()
out = open(r'G:\EmuSrc\cps2recomp\work\jump_punch.txt', 'w', encoding='utf-8')


def method_body(name):
    m = re.search(r'(?:public|private|internal|protected)[^\n]*\b' + name + r'\s*\(', t)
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
    return '// UNTERMINATED: ' + name


for name in ('关羽_A02B00C0C_浮空_1B20A', '关羽_A02B00C08_出拳_1B400'):
    body = method_body(name)
    out.write('\n===== %s (%d chars) =====\n%s\n' % (name, len(body), body))
    print('%s: %d chars' % (name, len(body)))
out.close()
