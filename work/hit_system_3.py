"""Who consumes the attacker's +0xAA damage accumulator and the difficulty word A5-0x5A?"""

import glob
import re

pats = {
    '+0xAA 读取': r'(?:rb|rw|rd)\([^)]*\+ 0xAA\)|0xAA\]',
    'A5-0x5A 难度字': r'A5_BASE - 0x5A',
    'HitTimer': r'HitTimer',
}
for label, pat in pats.items():
    print('=====', label, '=====')
    n_total = 0
    for p in glob.glob(r'G:\wof\wt1\wof_cs\src\**\*.cs', recursive=True):
        t = open(p, encoding='utf-8', errors='replace').read()
        for m in re.finditer(pat, t):
            n_total += 1
            line_start = t.rfind('\n', 0, m.start())
            line = t[line_start:t.find('\n', m.end())].strip()
            # only show lines that READ (rw/rd) or compare, skip the writer we know
            if n_total <= 12:
                print('  %s: %s' % (p.split('src')[-1][:28], line[:120]))
    print('  total:', n_total)
