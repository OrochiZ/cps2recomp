# -*- coding: utf-8 -*-
"""抽 Cps1EventObjectRuntime 里 开场对白/父循环/消息表消费 的函数体"""
import sys, re
sys.stdout.reconfigure(encoding='utf-8')
src = open(r'G:\wof\wt1\wof_cs\src\Cps1EventObjectRuntime.cs', encoding='utf-8').read()
print('file lines:', src.count('\n'))

def dump_func(name, maxc=4200):
    i = src.find(name)
    if i < 0:
        print('!!! not found:', name)
        return
    start = src.rfind('private', 0, i)
    if start < 0:
        start = src.rfind('internal', 0, i)
    if start < 0:
        start = src.rfind('public', 0, i)
    depth, j = 0, src.find('{', start)
    end = j
    while True:
        if src[end] == '{':
            depth += 1
        elif src[end] == '}':
            depth -= 1
            if depth == 0:
                break
        end += 1
    body = src[start:end + 1]
    print('======== %s (%d chars) ========' % (name, len(body)))
    print(body[:maxc])
    print()

for nm in ['生成第一关开场对白_对应ASM_156A8',
           '更新开场剧情1C对象父循环_部分对应ASM_5C5D8']:
    dump_func(nm)

# 消息表 0x56B06 的读取者: 找包含 0x56B06 / 56366 / 56394 的函数
for kw in ['0x56B06', '56366', '0x56394', '对话续接指针表']:
    idxs = [m.start() for m in re.finditer(re.escape(kw), src)][:3]
    for i in idxs:
        ln = src.count('\n', 0, i) + 1
        seg = src[max(0, i - 700):i + 900]
        print('====== ctx %s @line %d ======' % (kw, ln))
        print(seg)
        print()
