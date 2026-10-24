"""What's at 0x1C1DE and 0x39570, and the instructions before them (for the back-slice)?"""

import os
import re
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import m68k  # noqa: E402

mem = open(os.path.join(root, 'work', 'wofj', 'program.bin'), 'rb').read()
lines = [l.rstrip() for l in open(os.path.join(root, 'work', 'wofj', 'program.lst'), errors='replace')]
at = {}
for i, l in enumerate(lines):
    if re.match(r'[ >][0-9A-F]{6} ', l):
        at[int(l[1:7], 16)] = i

for probe in (0x1C1DE, 0x39570):
    print('=== %06X ===' % probe)
    idx = at.get(probe)
    if idx is None:
        print('  not in the decoded set!')
        continue
    for l in lines[max(0, idx - 8):idx + 2]:
        print('  ' + l)
