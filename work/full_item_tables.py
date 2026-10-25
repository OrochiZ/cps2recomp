"""Dumps ALL drop tables in full: 3 item categories, fallback, 3 weapon categories, weapon params."""

import struct

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()

def hexrow(b):
    return ' '.join('%02X' % x for x in b)

print('道具随机表 @04E9CE-04EA2D (3 类 × 32):')
for cat in range(3):
    print('  类%d: %s' % (cat, hexrow(mem[0x4E9CE + cat * 32:0x4E9CE + cat * 32 + 32])))
print('\n道具回退表 @04EA2E (32):')
print('  %s' % hexrow(mem[0x4EA2E:0x4EA2E + 32]))
print('\n武器随机表 @04EABC-04EB1B (3 类 × 32):')
for cat in range(3):
    print('  类%d: %s' % (cat, hexrow(mem[0x4EABC + cat * 32:0x4EABC + cat * 32 + 32])))
print('\n武器参数表 @04EB1C (8 × [ObjId,参数]):')
for i in range(8):
    oid, p = struct.unpack_from('>HH', mem, 0x4EB1C + i * 4)
    print('  %d: ObjId=%04X 参数=%04X' % (i, oid, p))

# item category value histograms for quick reading
import collections
for name, base in (('道具', 0x4E9CE), ('武器', 0x4EABC)):
    print('\n%s各类分布:' % name)
    for cat in range(3):
        h = collections.Counter(mem[base + cat * 32:base + cat * 32 + 32])
        print('  类%d: %s' % (cat, dict(sorted(h.items()))))
