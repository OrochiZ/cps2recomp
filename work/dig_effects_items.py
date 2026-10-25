"""Digs the real visual hit effects (blood/fire/crush) and the real CPS1 drop system."""

import re

t = open(r'G:\wof\wt1\wof_cs\src\Cps1HitEffectRuntime.cs', encoding='utf-8', errors='replace').read()
print('=== Cps1HitEffectRuntime.cs: %d bytes ===' % len(t))
methods = re.findall(r'(?:public|private|internal|protected)\s+(?:static\s+)?[\w<>\[\]]+\s+([\w\u4e00-\u9fff_0-9]+)\s*\(', t)
print('methods:', len(methods))
for m in dict.fromkeys(methods):
    print('  ', m)
for kw in ('血', '火', '烧', '粉碎', '爆', '命中类型', '特效类型'):
    n = t.count(kw)
    if n:
        print('kw %s: %d' % (kw, n))

t2 = open(r'G:\wof\wt1\wof_cs\src\Cps1SceneObjRuntime.cs', encoding='utf-8', errors='replace').read()
print('\n=== Cps1SceneObjRuntime.cs 掉落系统方法 ===')
methods2 = re.findall(r'(?:public|private|internal|protected)\s+(?:static\s+)?[\w<>\[\]]+\s+([\w\u4e00-\u9fff_0-9]+)\s*\(', t2)
for m in dict.fromkeys(methods2):
    if any(k in m for k in ('掉落', '道具', '物品', '生成地')):
        print('  ', m)
