# -*- coding: utf-8 -*-
"""找开场 NPC: 刘备/诸葛亮/传令兵 的 ObjId 与行为注释"""
import sys, os, re
sys.stdout.reconfigure(encoding='utf-8')
D = r'G:\wof\wt1\wof_cs\src'
kws = ['刘备', '劉備', '诸葛', '諸葛', '孔明', '传令', '傳令', '使 者', '使者',
       '报信', '開場', '开场', 'OP', '军师', '軍師']
for f in sorted(os.listdir(D)):
    if not f.endswith('.cs'):
        continue
    src = open(os.path.join(D, f), encoding='utf-8').read()
    for kw in kws:
        if kw in src:
            for m in re.finditer(re.escape(kw), src):
                i = m.start()
                line = src.count('\n', 0, i) + 1
                seg = src[max(0, i - 80):i + 120].replace('\n', ' ')
                print('%s:%d [%s] ...%s...' % (f, line, kw, seg[:180]))
            break
