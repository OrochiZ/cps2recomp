"""Dumps all 7 substates of jump and punch."""

import re

t = open(r'G:\wof\wt1\wof_cs\src\Cps1PlayerLogic.cs', encoding='utf-8', errors='replace').read()
out = open(r'G:\EmuSrc\cps2recomp\work\substates.txt', 'w', encoding='utf-8')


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


names = ['关羽_A02B00C0C_浮空起跳_1B21E', '关羽_A02B00C0C_浮空空中_1B26E',
         '关羽_A02B00C0C_浮空落地_1B2E8', '关羽_A02B00C0C_跳跃中踢_1B2AA',
         '关羽_A02B00C08_出拳连击检查_1B400', '关羽_A02B00C08_出拳执行_1B45E',
         '关羽_A02B00C08_出拳恢复_1B576']
for name in names:
    body = method_body(name)
    out.write('\n===== %s (%d chars) =====\n%s\n' % (name, len(body), body))
    print('%s: %d' % (name.split('_')[-1], len(body)))
out.close()
