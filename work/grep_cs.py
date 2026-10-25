# -*- coding: utf-8 -*-
"""在 wt1 C# 里找道具生成(4E956/4EA4E/OBJ26/NameId)的接线"""
import sys, os
sys.stdout.reconfigure(encoding='utf-8')
D = r'G:\wof\wt1\wof_cs\src'
kws = ['4E956', '4EA4E', 'NameId', '0x5E)', '+ 0x5E', '名字']
for f in sorted(os.listdir(D)):
    if not f.endswith('.cs'):
        continue
    src = open(os.path.join(D, f), encoding='utf-8').read()
    cnt = {k: src.count(k) for k in kws if k in src}
    if cnt:
        print(f, cnt)
