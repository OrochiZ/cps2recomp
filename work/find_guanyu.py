"""Where does Guan Yu (关羽) already live in the knowledge layers?"""

import glob
import re

# 1. the C# side: which files model him, and which animation/box terms appear
hits = {}
for p in glob.glob(r'G:\wof\wt1\wof_cs\src\**\*.cs', recursive=True):
    text = open(p, encoding='utf-8', errors='replace').read()
    for term in ('关羽', '动画表', '判定框', '碰撞框', '受击', '攻击框', '帧图', '动画帧'):
        n = text.count(term)
        if n:
            hits.setdefault(term, []).append((p.split('wof_cs')[-1], n))
for term, files in hits.items():
    files.sort(key=lambda f: -f[1])
    print('%s: %s' % (term, ', '.join('%s(%d)' % f for f in files[:4])))

# 2. CODEMAP: claims naming him
claims = [l for l in open(r'G:\wof\wt1\CODEMAP.md', encoding='utf-8', errors='replace')
          if '关羽' in l]
print('\nCODEMAP 关羽 claims: %d' % len(claims))
for l in claims[:8]:
    print('  ' + l.strip()[:110])
