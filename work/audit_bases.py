"""CRITICAL audit: do the decoder-text table bases agree with hardware truth?
Ground truth = wofj's runtime edges (targets actually jumped to). For every jump site that
has both a static table (decoder base) and runtime targets, check whether the recorded
targets are reachable as base+word-offset entries."""

import csv
import os
import re
import struct

work = r'G:\EmuSrc\cps2recomp\work'
jf = open(os.path.join(work, 'wofj', 'program.bin'), 'rb').read()

edges = {}
import urllib.request  # noqa: F401
data = open(r'D:\Test\FbaSrc\bin\wofj_edge_hit.edge', 'rb').read()
for src, tgt, typ in struct.iter_unpack('<IIB3x', data[8:]):
    if typ == 1:
        edges.setdefault(src, set()).add(tgt)


def sext16(w):
    return w - 0x10000 if w >= 0x8000 else w


agree = disagree = 0
examples = []
for name in ('jump_tables.csv', 'jump_tables_static.csv', 'jump_tables_weak.csv'):
    for r in csv.reader(open(os.path.join(work, 'wofj', 'ghidra_export', name))):
        if not r or r[0] == 'site_hex':
            continue
        site, base, kind = int(r[0], 16), int(r[1], 16), int(r[2])
        targets = edges.get(site)
        if not targets:
            continue
        # does a word-offset entry at base reach each recorded target?
        ok = True
        for t in targets:
            w = struct.unpack_from('>H', jf, base)[0] if False else None
            reachable = any(base + sext16(struct.unpack_from('>H', jf, base + 2 * i)[0]) == t
                            for i in range(64) if base + 2 * i + 2 <= 0x100000)
            if not reachable:
                ok = False
                break
        if ok:
            agree += 1
        else:
            disagree += 1
            if len(examples) < 5:
                # try the spec convention: base+2
                alt_ok = any((base + 2) + sext16(
                    struct.unpack_from('>H', jf, base + 2 + 2 * i)[0]) == t
                    for t in targets for i in range(64) if base + 2 + 2 * i + 2 <= 0x100000)
                examples.append((site, base, len(targets), alt_ok))

print('sites with runtime ground truth AND a registered table: %d' % (agree + disagree))
print('decoder-base tables whose entries reach ALL runtime targets: %d' % agree)
print('disagreeing: %d' % disagree)
for site, base, n, alt in examples:
    print('  site %06X base %06X (%d targets); base+2 fixes it: %s' % (site, base, n, alt))
