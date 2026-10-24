"""Recon for the Guan Yu idle slice: where are the animation facts, does the C# read ROM
data or embed it, and is there reusable tile/palette decoding?"""

import glob
import re

SRC = r'G:\wof\wt1\wof_cs\src'

# 1. does the C# load the real ROM, or is everything transcribed?
for pat in ('ReadAllBytes', 'tk2', 'rom', 'ROM加载', '加载ROM', '.zip'):
    hits = []
    for p in glob.glob(SRC + r'\**\*.cs', recursive=True):
        t = open(p, encoding='utf-8', errors='replace').read()
        n = t.count(pat)
        if n:
            hits.append((p.split('src')[-1], n))
    if hits:
        hits.sort(key=lambda h: -h[1])
        print('%-16s %s' % (pat, ', '.join('%s(%d)' % h for h in hits[:3])))

# 2. Guan Yu idle: find the standing-state code and what it references
logic = open(SRC + r'\Cps1PlayerLogic.cs', encoding='utf-8', errors='replace').read().splitlines()
idle_hits = [i for i, l in enumerate(logic) if re.search(r'站立|待机|Idle|idle', l)]
print('\nCps1PlayerLogic.cs: %d lines total; 站立/待机/idle at %d places'
      % (len(logic), len(idle_hits)))
for i in idle_hits[:10]:
    print('  %5d: %s' % (i + 1, logic[i].strip()[:100]))

# 3. the animation-frame data shape: sample lines around the first idle hit with 0x numbers
if idle_hits:
    lo = max(0, idle_hits[0] - 5)
    hi = min(len(logic), idle_hits[0] + 25)
    print('\ncontext around first hit:')
    for i in range(lo, hi):
        if '0x' in logic[i] or '动画' in logic[i]:
            print('  %5d: %s' % (i + 1, logic[i].strip()[:110]))

# 4. tile/palette decoding in the debug renderer
dr = open(SRC + r'\Cps1DebugRenderer.cs', encoding='utf-8', errors='replace').read()
print('\nCps1DebugRenderer.cs: %d bytes' % len(dr))
for term in ('tile', 'Tile', '调色', 'palette', 'Palette', '4bpp', 'tilemap'):
    print('  %-10s %d' % (term, dr.count(term)))
