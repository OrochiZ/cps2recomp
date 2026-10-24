"""Dumps SUB_112E (walk movement + walk animation selection) - simple version."""

import glob
import re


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


for p in glob.glob(r'G:\wof\wt1\wof_cs\src\**\*.cs', recursive=True):
    t = open(p, encoding='utf-8', errors='replace').read()
    body = method_body(t, 'SUB_112E')
    if body:
        open(r'G:\EmuSrc\cps2recomp\work\sub112e.txt', 'w', encoding='utf-8').write(body)
        print('from %s: %d chars' % (p.split('src')[-1], len(body)))
        break
else:
    print('not found')
