"""Retracts the 14 definite-data seeds from entries.txt (their own bytes decode as '?'),
then the next recomp run is the clean final state."""

work = r'G:\EmuSrc\cps2recomp\work\wofj'
BAD = {0x00FD4E, 0x01012C, 0x0119C6, 0x01A916, 0x051B98,          # hand seeds on data
       0x00E5E4, 0x01218E, 0x013934, 0x01F6BC, 0x0450B4,          # C# TX seeds on data
       0x0497D4, 0x04E55E, 0x04E74E, 0x053BB0}

lines = [l for l in open(work + r'\entries.txt').read().splitlines()]
kept = [l for l in lines if not (l and not l.startswith('#') and int(l.split('#')[0], 16) in BAD)]
open(work + r'\entries.txt', 'w').write('\n'.join(kept) + '\n')
print('entries: %d -> %d (retracted %d data seeds)' % (
    sum(1 for l in lines if l and not l.startswith('#')),
    sum(1 for l in kept if l and not l.startswith('#')), len(lines) - len(kept)))
