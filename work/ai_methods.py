"""Lists the AI's decision/positioning method names."""

import re

t = open(r'G:\wof\wt1\wof_cs\src\Cps1EnemyAI.cs', encoding='utf-8', errors='replace').read()
methods = re.findall(r'(?:public|private|internal|protected)\s+(?:static\s+)?[\w<>\[\]]+\s+([\w\u4e00-\u9fff_0-9]+)\s*\(', t)
seen = []
for m in methods:
    if m not in seen:
        seen.append(m)
print('unique methods:', len(seen))
keys = ('站位', '决策', '目标', '难度', '等待', '选择', '接近', '轮', '环', 'AI', '攻击', '移动')
picked = [m for m in seen if any(k in m for k in keys)]
for m in picked[:70]:
    print(' ', m)
