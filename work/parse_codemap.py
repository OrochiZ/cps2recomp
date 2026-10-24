"""Parses wt1/wt2 CODEMAP.md, joins each claim with the static translation and the executed
bitmap, computes the confidence tier, and writes csharp_claims.csv for the Ghidra import."""

import csv
import re

work = r'G:\EmuSrc\cps2recomp\work\wofj'
DEGREE = {'对应asm': 3, '部分对应asm': 2, '可能对应asm': 1, '无对应asm': 0}

# the knowledge sources to join against
decoded = set(int(l[1:7], 16) for l in open(work + r'\program.lst', errors='replace')
              if l[:1] in ('>', ' ') and len(l) > 7 and l[1] != ' ')
bit = open(r'D:\Test\FbaSrc\bin\wofj_pc_hit.bit', 'rb').read()


def ran(a):
    return a >> 3 < len(bit) and (bit[a >> 3] >> (a & 7)) & 1


claims = []
for wt, path in (('wt1', r'G:\wof\wt1\CODEMAP.md'), ('wt2', r'G:\wof\wt2\CODEMAP.md')):
    for line in open(path, encoding='utf-8', errors='replace'):
        m = re.match(r'\|\s*(0x[0-9A-Fa-f]+)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|', line)
        if not m:
            continue
        addr = int(m.group(1), 16)
        if not 0x400 <= addr < 0x100000 or addr & 1:
            continue
        degree_txt = m.group(2).strip()
        degree = DEGREE.get(degree_txt.lower())
        if degree is None:
            continue
        claims.append((addr, degree, degree_txt, wt, m.group(3).strip(), m.group(4).strip()))

per_tree = {wt: {} for wt in ('wt1', 'wt2')}
for addr, degree, dtxt, wt, name, loc in claims:
    per_tree[wt].setdefault(addr, []).append((degree, name))

out = []
for addr, degree, dtxt, wt, name, loc in claims:
    static = addr in decoded
    execd = ran(addr)
    other = 'wt2' if wt == 'wt1' else 'wt1'
    agrees = any(d >= 2 for d, _ in per_tree[other].get(addr, []))
    if not static and not execd:
        tier = 'TX'           # the address is not code any source can see
    elif static and execd and degree == 3:
        tier = 'T1'           # three sources agree
    elif (static and execd) or (static and degree >= 2) or (execd and degree == 3):
        tier = 'T2'           # two sources
    else:
        tier = 'T3'           # code exists, but only the claim says what it is
    hardware = degree == 0 and (static or execd)
    out.append([addr, wt, tier, dtxt, 'yes' if static else 'no', 'yes' if execd else 'no',
                'yes' if agrees else 'no', 'yes' if hardware else 'no', name, loc])

with open(work + r'\ghidra_export\csharp_claims.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['address_hex', 'tree', 'tier', 'degree', 'in_static_translation', 'executed',
                'other_tree_agrees', 'hardware_only_claim', 'function_name', 'location'])
    w.writerows([['%06X' % r[0]] + r[1:] for r in out])

import collections
print('claims: %d (wt1 %d, wt2 %d)' % (len(out), sum(1 for r in out if r[1] == 'wt1'),
                                       sum(1 for r in out if r[1] == 'wt2')))
print('by tier:', dict(collections.Counter(r[2] for r in out)))
print('hardware-only claims (无对应ASM at code):', sum(1 for r in out if r[7] == 'yes'))
tx = sorted(set(r[0] for r in out if r[2] == 'TX'))
print('TX claim addresses (unseen by static+dynamic): %d' % len(tx))
print('  first:', ', '.join('%06X' % a for a in tx[:10]))
