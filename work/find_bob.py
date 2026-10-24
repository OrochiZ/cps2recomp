"""Finds the walk bob: grep the C# fact layer for it, and dump SUB_1E3C."""

import glob
import re

SRC = r'G:\wof\wt1\wof_cs\src'
print('--- terms in C# ---')
for term in ('起伏', '上下浮动', '浮动', '颠簸', '走路', 'Y抖动', '抖动Y', '行走Y', '步频'):
    hits = []
    for p in glob.glob(SRC + r'\**\*.cs', recursive=True):
        t = open(p, encoding='utf-8', errors='replace').read()
        n = t.count(term)
        if n:
            hits.append((p.split('src')[-1], n))
    if hits:
        hits.sort(key=lambda h: -h[1])
        print('%s: %s' % (term, ', '.join('%s(%d)' % h for h in hits[:5])))

print('\n--- SUB_1E3C ---')


def method_body(t, name):
    m = re.search(r'(?:public|private|internal|protected)[^\n]*\b' + name + r'\s*\(', t)
    if not m:
        return None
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
    return None


for p in glob.glob(SRC + r'\**\*.cs', recursive=True):
    t = open(p, encoding='utf-8', errors='replace').read()
    body = method_body(t, 'SUB_1E3C')
    if body:
        open(r'G:\EmuSrc\cps2recomp\work\sub1e3c.txt', 'w', encoding='utf-8').write(body)
        print('from %s: %d chars' % (p.split('src')[-1], len(body)))
        break
else:
    print('SUB_1E3C not found by that name; searching 1E3C mentions...')
    for p in glob.glob(SRC + r'\**\*.cs', recursive=True):
        t = open(p, encoding='utf-8', errors='replace').read()
        if '1E3C' in t:
            i = t.find('1E3C')
            print('  %s: %s' % (p.split('src')[-1], t[t.rfind('\n', 0, i):t.find('\n', i)].strip()[:110]))
