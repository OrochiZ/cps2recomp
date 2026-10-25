# -*- coding: utf-8 -*-
import struct, sys
sys.stdout.reconfigure(encoding='utf-8')
data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
def rw(a): return struct.unpack('>H', data[a:a + 2])[0]
print('0x4EB1C 32B:', ' '.join('%02X' % b for b in data[0x4EB1C:0x4EB3C]))
print('0x4EB3C 16B:', ' '.join('%02X' % b for b in data[0x4EB3C:0x4EB4C]))
for a in (0xE81FC, 0xE8206, 0xE824A, 0xE8254, 0xE8264, 0xE83A6, 0xE8398, 0xE822E):
    raw = data[a:a + 26]
    txt = ''.join(chr(b) if 32 <= b < 127 else ('|' if b == 0xFF else '.') for b in raw)
    print('%06X: %s | %04X %04X' % (a, txt, rw(a), rw(a + 2)))
