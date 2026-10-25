# -*- coding: utf-8 -*-
"""抽出 Cps1LevelScript.cs 的 处理记录_10708 (命令分发) 与 取得记录长度_10744"""
import sys, re
sys.stdout.reconfigure(encoding='utf-8')
src = open(r'G:\wof\wt1\wof_cs\src\Cps1LevelScript.cs', encoding='utf-8').read()

# 找到处理记录函数体 (从函数签名到下一个同级函数)
i = src.find('处理记录_10708')
if i < 0:
    i = src.find('处理记录')
# 向前找函数签名行首
start = src.rfind('\n', 0, src.rfind('private', 0, i))
start = src.rfind('private', 0, i)
# 函数体: 数大括号
depth = 0
j = src.find('{', start)
end = j
while True:
    if src[end] == '{':
        depth += 1
    elif src[end] == '}':
        depth -= 1
        if depth == 0:
            break
    end += 1
print('===== 处理记录_10708 (%d chars) =====' % (end - start))
print(src[start:end + 1])

k = src.find('取得记录长度')
if k >= 0:
    ks = src.rfind('private', 0, k)
    depth = 0
    j2 = src.find('{', ks)
    e2 = j2
    while True:
        if src[e2] == '{':
            depth += 1
        elif src[e2] == '}':
            depth -= 1
            if depth == 0:
                break
        e2 += 1
    print()
    print('===== 取得记录长度 =====')
    print(src[ks:e2 + 1])
