"""Digs the stage index table + the master flow (who schedules title/select/cutscenes)."""

import glob
import re

SRC = r'G:\wof\wt1\wof_cs\src'


def body_of_file(fname, name):
    t = open(SRC + '\\' + fname, encoding='utf-8', errors='replace').read()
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


b = body_of_file('Cps1LevelScript.cs', '首读关卡编号并装入脚本_对应ASM_1063A')
open(r'G:\EmuSrc\cps2recomp\work\stage_index.txt', 'w', encoding='utf-8').write(b or 'NOT FOUND')
print('=== 首读关卡编号并装入脚本 ===')
print((b or 'NOT FOUND')[:1800])

print('\n=== 总流程关键词 ===')
for p in glob.glob(SRC + r'\**\*.cs', recursive=True):
    t = open(p, encoding='utf-8', errors='replace').read()
    for kw in ('标题画面', '选人', '剧情', '演出模式', '游戏模式', '场景切换', '主循环',
               '总调度', '流程状态', 'A5 + 0x1E2', '0x1E2'):
        n = t.count(kw)
        if n:
            print('  %-34s %-10s %d' % (p.split('\\')[-1][:32], kw, n))
