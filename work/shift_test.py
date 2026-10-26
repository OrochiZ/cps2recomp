"""Sanity-checks wofch's assembly (vectors) and tests the moved-code hypothesis by
cross-correlation over shifts."""

import struct

work = r'G:\EmuSrc\cps2recomp\work'
jf = open(work + r'\wofj\program.bin', 'rb').read()
ch = open(work + r'\wofch_program.bin', 'rb').read()

print('wofch vectors: reset %06X, L1 %06X, L2 %06X'
      % (struct.unpack_from('>I', ch, 4)[0], struct.unpack_from('>I', ch, 0x64)[0],
         struct.unpack_from('>I', ch, 0x68)[0]))

# shift correlation: for shift s, how many sampled bytes match ch[i] == jf[i+s]?
best = []
for s in range(-0x2000, 0x2001, 2):
    n = same = 0
    for i in range(0x400, 0x62000, 64):
        j = i + s
        if 0 <= j < len(jf):
            n += 1
            same += (ch[i] == jf[j])
    if n:
        best.append((same / n, s))
best.sort(reverse=True)
print('best shifts (ratio, shift):', [('%.2f' % r, s) for r, s in best[:6]])

# and the same for the data tail (0x63000-0x100000)
best2 = []
for s in range(-0x4000, 0x4001, 2):
    n = same = 0
    for i in range(0x70000, 0x100000, 64):
        j = i + s
        if 0 <= j < len(jf):
            n += 1
            same += (ch[i] == jf[j])
    if n:
        best2.append((same / n, s))
best2.sort(reverse=True)
print('data-tail best shifts:', [('%.2f' % r, s) for r, s in best2[:6]])
