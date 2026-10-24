"""One idle frame-descriptor block (ends at 0x71042, 60 bytes) + does VideoRenderer decode tiles?"""

import re

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
end = 0x71042
start = end - 0x3C
print('frame descriptor block %06X-%06X:' % (start, end))
for row in range(0x3C // 16 + 1):
    off = start + row * 16
    chunk = mem[off:min(off + 16, end)]
    print('  %06X: %s' % (off, ' '.join('%02X' % b for b in chunk)))

t = open(r'G:\wof\wt1\wof_cs\src\Cps1VideoRenderer.cs', encoding='utf-8', errors='replace').read()
print('\nCps1VideoRenderer.cs terms:')
for term in ('tile', 'Tile', '调色', 'palette', 'Palette', '4bpp', '画像素', '渲染', 'Graphics', 'Bitmap', 'png', 'PNG'):
    n = t.count(term)
    if n:
        print('  %-10s %d' % (term, n))
m = re.findall(r'(?:public|private)[^\n]{0,80}\n', t)
print('\nmethods:')
for sig in m[:24]:
    print('  ' + sig.strip()[:100])
