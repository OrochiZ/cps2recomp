# -*- coding: utf-8 -*-
"""搜系统层: 标题/选人/序幕/演出/事件对象 的实现位置"""
import sys, os, re
sys.stdout.reconfigure(encoding='utf-8')
D = r'G:\wof\wt1\wof_cs\src'
kws = ['选人', '選人', '标题', '標題', '序幕', '片头', '演出', 'demo', 'Demo',
       'DEMO', 'attract', 'Attract', '事件对象', 'EventObj']
seen = set()
for f in sorted(os.listdir(D)):
    if not f.endswith('.cs'):
        continue
    src = open(os.path.join(D, f), encoding='utf-8').read()
    for kw in kws:
        cnt = src.count(kw)
        if cnt == 0:
            continue
        idxs = [m.start() for m in re.finditer(re.escape(kw), src)][:4]
        for i in idxs:
            ln = src.count('\n', 0, i) + 1
            seg = src[max(0, i - 60):i + 100].replace('\n', ' ')
            key = (f, ln // 40)
            if key in seen:
                continue
            seen.add(key)
            print('%s:%-5d [%s×%d] ...%s...' % (f, ln, kw, cnt, seg[:170]))
