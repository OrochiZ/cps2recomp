# -*- coding: utf-8 -*-
"""全部 0x56394/0x56366/续接指针表 的代码上下文"""
import sys, re
sys.stdout.reconfigure(encoding='utf-8')
src = open(r'G:\wof\wt1\wof_cs\src\Cps1EventObjectRuntime.cs', encoding='utf-8').read()
for kw in ['0x56394', '0x56366', '0x5636E', '对话续接指针表', '0x568EE']:
    print('################ %s ################' % kw)
    for m in list(re.finditer(re.escape(kw), src))[:3]:
        i = m.start()
        ln = src.count('\n', 0, i) + 1
        print('---- @line %d ----' % ln)
        print(src[max(0, i - 1400):i + 1600])
        print()
