# -*- coding: utf-8 -*-
"""MiscObjRuntime 里全部 +0x5E (NameId) 写入的上下文"""
import sys, re
sys.stdout.reconfigure(encoding='utf-8')
src = open(r'G:\wof\wt1\wof_cs\src\Cps1MiscObjRuntime.cs', encoding='utf-8').read()
for m in re.finditer(r'0x5E', src):
    i = m.start()
    seg = src[max(0, i - 700):i + 300]
    print('====== @%d ======' % i)
    print(seg)
    print()
