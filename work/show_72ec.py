import os
import re
import struct
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import m68k  # noqa: E402

work = os.path.join(root, 'work', 'wofj')
mem = open(os.path.join(work, 'program.bin'), 'rb').read()
print('original @72EC: %08X' % struct.unpack_from('>I', mem, 0x72EC)[0])

lines = [l.rstrip() for l in open(os.path.join(work, 'program.lst'), errors='replace')]
sel = [l for l in lines if re.match(r'[ >][0-9A-F]{6} ', l) and 0x72C0 <= int(l[1:7], 16) <= 0x7310]
print('\n'.join(sel))
