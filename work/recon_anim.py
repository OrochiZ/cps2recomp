"""Reads SUB_247C (the animation-script interpreter) and checks the video renderer for
reusable tile/palette decoding."""

import glob
import re

SRC = r'G:\wof\wt1\wof_cs\src'

# where is SUB_247C defined?
for p in glob.glob(SRC + r'\**\*.cs', recursive=True):
    t = open(p, encoding='utf-8', errors='replace').read()
    if 'SUB_247C' in t and ('static' in t or 'void SUB_247C' in t):
        idx = t.find('SUB_247C')
        # find the definition (not call): look for the pattern with ref OBJ
        for m in re.finditer(r'(?:public|private|internal)\s+(?:static\s+)?void\s+SUB_247C', t):
            start = m.start()
            print('=== %s (offset %d) ===' % (p.split('src')[-1], start))
            print(t[start:start + 5000])
            break
        break
