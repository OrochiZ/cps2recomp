import csv

work = r'G:\EmuSrc\cps2recomp\work\wofj'
decoded = set(int(l[1:7], 16) for l in open(work + r'\program.lst', errors='replace')
              if l[:1] in ('>', ' ') and len(l) > 7 and l[1] != ' ')
rows = [r for r in csv.reader(open(work + r'\ghidra_export\basepreimp_functions.csv'))
        if r and r[0] != 'entry']
hand_out = [int(a, 16) for a, t in rows if t == '0' and int(a, 16) not in decoded]

for tag, path in (('wt1', r'G:\wof\wt1\CODEMAP.md'), ('wt2', r'G:\wof\wt2\CODEMAP.md')):
    txt = open(path, encoding='utf-8', errors='replace').read().lower()
    hit = sum(1 for a in hand_out if ('0x%x' % a) in txt)
    print('%s CODEMAP mentions %d of the 182 uncovered hand entries' % (tag, hit))
