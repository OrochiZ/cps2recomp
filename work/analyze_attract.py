"""After the attract run: what new code did it execute, and how many of the 217 candidate
entries (182 hand + 35 C# TX) are now verified? Read-only; run after the emulator exits."""

import csv

work = r'G:\EmuSrc\cps2recomp\work\wofj'
BIN = r'D:\Test\FbaSrc\bin'


def hits(path):
    b = open(path, 'rb').read()
    return set(pc for pc in range(0, min(0x100000, len(b) * 8), 2)
               if (b[pc >> 3] >> (pc & 7)) & 1)


before = hits(BIN + r'\wofj_pc_hit.bit.bak_playthrough')
after = hits(BIN + r'\wofj_pc_hit.bit')
new = after - before
print('executed before: %d; after: %d; NEW from attract: %d' % (len(before), len(after), len(new)))
if not new:
    print('nothing new recorded (did the emulator run?)')
    raise SystemExit

decoded = set(int(l[1:7], 16) for l in open(work + r'\program.lst', errors='replace')
              if l[:1] in ('>', ' ') and len(l) > 7 and l[1] != ' ')
new_uncovered = sorted(new - decoded)
print('new executed outside the current translation: %d addresses' % len(new_uncovered))
if new_uncovered:
    runs = []
    for a in new_uncovered:
        if runs and a - runs[-1][1] <= 16:
            runs[-1][1] = a
        else:
            runs.append([a, a])
    print('  clusters: %d, largest: %s' % (len(runs), '; '.join(
        '%06X-%06X' % (r[0], r[1]) for r in sorted(runs, key=lambda r: r[0] - r[1])[:8])))

rows = [r for r in csv.reader(open(work + r'\ghidra_export\basepreimp_functions.csv'))
        if r and r[0] != 'entry']
hand_out = set(int(a, 16) for a, t in rows if t == '0' and int(a, 16) not in decoded)
tx = set(int(r[0], 16) for r in csv.reader(open(work + r'\ghidra_export\csharp_claims.csv'))
         if r and r[0] != 'address_hex' and r[2] == 'TX')
print('candidates now VERIFIED by attract: hand %d/%d, C#-TX %d/%d'
      % (len(hand_out & after), len(hand_out), len(tx & after), len(tx)))
