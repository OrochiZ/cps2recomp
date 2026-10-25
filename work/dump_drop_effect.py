"""Dumps the drop selector (4E604) and the hit-effect creator (8366/1876)."""

import re


def body_of_file(path, name):
    t = open(path, encoding='utf-8', errors='replace').read()
    m = re.search(r'(?:public|private|internal|protected)[^\n]*\b' + re.escape(name) + r'\s*\(', t)
    if not m:
        return '// NOT FOUND ' + name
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


out = open(r'G:\EmuSrc\cps2recomp\work\drop_effect.txt', 'w', encoding='utf-8')
for path, name in ((r'G:\wof\wt1\wof_cs\src\Cps1SceneObjRuntime.cs', '处理场景掉落选择_对应ASM_4E604'),
                   (r'G:\wof\wt1\wof_cs\src\Cps1HitEffectRuntime.cs', '创建普通攻击命中特效_可能对应ASM_8366'),
                   (r'G:\wof\wt1\wof_cs\src\Cps1HitEffectRuntime.cs', '创建命中特效_可能对应ASM_1876')):
    b = body_of_file(path, name)
    out.write('\n===== %s (%d chars) =====\n%s\n' % (name, len(b), b))
    print('%s: %d' % (name[:24], len(b)))
out.close()
