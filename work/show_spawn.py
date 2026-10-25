# -*- coding: utf-8 -*-
"""提取 MiscObjRuntime 里 4E956/4EA4E 附近 NameId/OBJ26 的写法"""
import sys
sys.stdout.reconfigure(encoding='utf-8')
src = open(r'G:\wof\wt1\wof_cs\src\Cps1MiscObjRuntime.cs', encoding='utf-8').read()
for kw in ['4E956', '4EA4E']:
    i = 0
    while True:
        i = src.find(kw, i)
        if i < 0:
            break
        print('======== %s @%d ========' % (kw, i))
        print(src[i:i+3500])
        print()
        i += 1
