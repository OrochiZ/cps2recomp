import glob
import re

for p in glob.glob(r'G:\wof\wt1\wof_cs\src\**\*.cs', recursive=True):
    t = open(p, encoding='utf-8', errors='replace').read()
    for m in re.finditer(r'\+ 0xA2\)', t):
        ls = t.rfind('\n', 0, m.start())
        le = t.find('\n', m.end())
        print('%s: %s' % (p.split('\\')[-1][:26], t[ls:le].strip()[:125]))
