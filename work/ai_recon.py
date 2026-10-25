"""Structural recon of Cps1EnemyAI.cs: method inventory + behavior keywords."""

import collections
import re

t = open(r'G:\wof\wt1\wof_cs\src\Cps1EnemyAI.cs', encoding='utf-8', errors='replace').read()
print('file: %.1f MB, %d lines' % (len(t) / 1048576, t.count('\n')))

methods = re.findall(r'(?:public|private|internal|protected)\s+(?:static\s+)?[\w<>\[\]]+\s+([\w\u4e00-\u9fff]+)\s*\(', t)
print('methods:', len(methods))

# group method names by their behavioral prefix
groups = collections.Counter()
for m in methods:
    for key in ('摸鱼', '绕后', '背后', '站位', '名额', '攻击权', '徘徊', '闲逛', '等待', '撤退',
                '接近', '包围', '游走', '轮换', '挑衅', '犹豫', '观望', '偷袭', '合围', '让位',
                '决策', '选择', '目标', '难度', 'AI', '环'):
        if key in m:
            groups[key] += 1
            break
    else:
        groups['(其他)'] += 1
print('method-name themes:', dict(groups.most_common(24)))

# keyword density in comments+code
for kw in ('摸鱼', '绕后', '背后', '名额', '令牌', '攻击权', '同时攻击', '包围', '站位',
           '徘徊', '游走', '撤退', '士气', '怒', '难度', '群战', '轮'):
    n = t.count(kw)
    if n:
        print('  %-6s %d' % (kw, n))
