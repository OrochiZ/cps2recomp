"""Do the C# TX addresses and the hand-uncovered entries corroborate each other?"""

import csv
import re

work = r'G:\EmuSrc\cps2recomp\work\wofj'
decoded = set(int(l[1:7], 16) for l in open(work + r'\program.lst', errors='replace')
              if l[:1] in ('>', ' ') and len(l) > 7 and l[1] != ' ')
rows = [r for r in csv.reader(open(work + r'\ghidra_export\basepreimp_functions.csv'))
        if r and r[0] != 'entry']
hand_out = set(int(a, 16) for a, t in rows if t == '0' and int(a, 16) not in decoded)

tx = sorted(set(int(r[0], 16) for r in csv.reader(open(work + r'\ghidra_export\csharp_claims.csv'))
                if r and r[0] != 'address_hex' and r[2] == 'TX'))
both = sorted(hand_out & set(tx))
print('hand-uncovered entries: %d; C# TX addresses: %d; corroborated by BOTH: %d'
      % (len(hand_out), len(tx), len(both)))
print('corroborated:', ', '.join('%06X' % a for a in both) or '(none)')
