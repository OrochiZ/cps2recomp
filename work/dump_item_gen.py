"""Dumps the real item/weapon drop generators (the true CPS1 item enumeration)."""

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


out = open(r'G:\EmuSrc\cps2recomp\work\item_gen.txt', 'w', encoding='utf-8')
for path, name in ((r'G:\wof\wt1\wof_cs\src\Cps1SceneObjRuntime.cs', '生成ObjId0道具掉落_对应ASM_4E956'),
                   (r'G:\wof\wt1\wof_cs\src\Cps1SceneObjRuntime.cs', '生成ObjId3武器掉落_对应ASM_4EA4E')):
    b = body_of_file(path, name)
    out.write('\n===== %s (%d chars) =====\n%s\n' % (name, len(b), b))
    print('%s: %d' % (name[:20], len(b)))
out.close()
