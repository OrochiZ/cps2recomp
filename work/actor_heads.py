# -*- coding: utf-8 -*-
"""每个 Cps1Actor*.cs 的头部注释 = 该 ObjId 是谁; 顺带找 选人/开场/标题 链"""
import sys, os, re
sys.stdout.reconfigure(encoding='utf-8')
D = r'G:\wof\wt1\wof_cs\src'
for f in sorted(os.listdir(D)):
    if not (f.startswith('Cps1Actor') and f.endswith('.cs')):
        continue
    src = open(os.path.join(D, f), encoding='utf-8').read()
    head = '\n'.join(src.split('\n')[:14])
    print('========', f, '(%d lines)' % src.count('\n'))
    print(head)
    print()
