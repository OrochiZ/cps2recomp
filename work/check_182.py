"""Are the 182 uncovered hand function entries real code? Check against the executed bitmap."""

import csv

work = r'G:\EmuSrc\cps2recomp\work\wofj'
bit = open(r'D:\Test\FbaSrc\bin\wofj_pc_hit.bit', 'rb').read()
decoded = set(int(l[1:7], 16) for l in open(work + r'\program.lst', errors='replace')
              if l[:1] in ('>', ' ') and len(l) > 7 and l[1] != ' ')

rows = [r for r in csv.reader(open(work + r'\ghidra_export\basepreimp_functions.csv'))
        if r and r[0] != 'entry']
hand_out = [int(a, 16) for a, t in rows if t == '0' and int(a, 16) not in decoded]

ran = near = neither = 0
for a in hand_out:
    if a >> 3 < len(bit) and (bit[a >> 3] >> (a & 7)) & 1:
        ran += 1
        continue
    near_ran = any(a >> 3 < len(bit) and (bit[a >> 3] >> (a & 7)) & 1
                   for a2 in (a - 2, a + 2, a + 4) if a2 > 0)
    if near_ran:
        near += 1
    else:
        neither += 1
print('uncovered hand entries: %d; executed exactly: %d; within 2 instructions of executed: %d; unexecuted: %d'
      % (len(hand_out), ran, near, neither))
