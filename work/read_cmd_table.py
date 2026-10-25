"""Reads the level-script command table @0x10744 and samples the stage data region."""

import struct

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()

print('=== 命令表 @010744, 前 64 字节 ===')
for off in range(0, 64, 8):
    chunk = mem[0x10744 + off:0x10744 + off + 8]
    print('  +%02X: %s | as words: %s' % (off, ' '.join('%02X' % b for b in chunk),
          ' '.join('%04X' % w for w in struct.unpack('>4H', chunk))))

# handler table guess: longs right after? read 0x10784 as longs
print('\n=== @010784 起的 long 候选(处理器表?) ===')
for off in range(0, 40, 8):
    lo, hi = struct.unpack_from('>II', mem, 0x10784 + off)
    print('  +%02X: %08X %08X' % (off, lo, hi))

# sample stage data at two @0x57D4 targets: do they look like type-tagged records?
print('\n=== @057D4 表前几项指针与目标数据 ===')
for i in range(4):
    ptr = struct.unpack_from('>I', mem, 0x57D4 + i * 4)[0]
    data = mem[ptr:ptr + 16]
    print('  [%d] -> %06X: %s' % (i, ptr, ' '.join('%02X' % b for b in data)))
