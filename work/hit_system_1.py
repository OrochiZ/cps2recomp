"""Digs the hit system: the attack serial (1702), and where the damage table 0x6DB44 is read."""

import glob
import re


def body_of(name, t):
    m = re.search(r'(?:public|private|internal|protected)[^\n]*\b' + re.escape(name) + r'\s*\(', t)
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


out = open(r'G:\EmuSrc\cps2recomp\work\hit_system.txt', 'w', encoding='utf-8')
# 1. the attack serial
for p in glob.glob(r'G:\wof\wt1\wof_cs\src\**\*.cs', recursive=True):
    t = open(p, encoding='utf-8', errors='replace').read()
    b = body_of('攻击计数递增_1702', t)
    if b:
        out.write('===== 攻击计数递增_1702 (%s) =====\n%s\n' % (p.split('src')[-1], b))
        print('1702 dumped from', p.split('src')[-1])
        break

# 2. every read of the damage table 0x6DB44 / PLAYER_ATTACK_PARAMETER_TABLE
t = open(r'G:\wof\wt1\wof_cs\src\Cps1Collision.cs', encoding='utf-8', errors='replace').read()
hits = []
for m in re.finditer(r'PLAYER_ATTACK_PARAMETER_TABLE|0x6[dD][bB]44', t):
    line_start = t.rfind('\n', 0, m.start())
    line_end = t.find('\n', m.end())
    hits.append(t[line_start:line_end])
print('damage-table mentions in Cps1Collision.cs:', len(hits))
for h in hits[:14]:
    out.write('--- 6DB44 usage: ' + h.strip()[:200] + '\n')

# 3. hit-once / re-hit mechanism keywords
for kw in ('HitTimer', '攻击ID', '连击ID', '上次攻击', '已命中', '重复命中', '再次命中'):
    n = t.count(kw)
    if n:
        print('Cps1Collision %-8s: %d' % (kw, n))
out.close()
