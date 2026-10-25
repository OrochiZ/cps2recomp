# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding='utf-8')
src = open(r'G:\wof\wt1\wof_cs\src\Cps1LevelScript.cs', encoding='utf-8').read()
print('total lines:', src.count('\n'))
for kw in ['处理记录', '10708', '10744']:
    i = src.find(kw)
    print('=== first', kw, 'at', i, '===')
    if i >= 0:
        print(src[max(0, i - 300):i + 2500])
        break
