"""Dumps the shared AI core: decision processor, positioning offset, budget scheduler."""

import re

t = open(r'G:\wof\wt1\wof_cs\src\Cps1EnemyAI.cs', encoding='utf-8', errors='replace').read()
out = open(r'G:\EmuSrc\cps2recomp\work\ai_core.txt', 'w', encoding='utf-8')


def body_of(name):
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
    return '// UNTERMINATED: ' + name


for name in ('Enemy_ProcessAIDecision_3C6A',
             '对象_写入侧向站位偏置B0_按目标X_可能对应ASM_3F0C',
             '执行预算边界续跑对象AI_无对应ASM',
             '对象_随机选择活动目标_对应ASM_3E1E'):
    b = body_of(name)
    out.write('\n===== %s (%d chars) =====\n%s\n' % (name, len(b), b))
    print('%s: %d' % (name[:40], len(b)))
out.close()
