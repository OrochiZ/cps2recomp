# -*- coding: utf-8 -*-
"""找命令解释器主循环: 搜 switch / case / 10744 / UpdateScript"""
import sys, re
sys.stdout.reconfigure(encoding='utf-8')
src = open(r'G:\wof\wt1\wof_cs\src\Cps1LevelScript.cs', encoding='utf-8').read()
lines = src.split('\n')
print('lines:', len(lines))
for idx, l in enumerate(lines):
    if re.search(r'case 0x|switch|10744|10708|UpdateScript|脚本命令|命令类型', l):
        print('%4d %s' % (idx + 1, l.rstrip()[:150]))
