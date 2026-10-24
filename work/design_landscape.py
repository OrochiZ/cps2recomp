"""The design-data landscape: pointers from code-region tables into the data region."""

import csv
import collections

work = r'G:\EmuSrc\cps2recomp\work\wofj'
CODE_END = 0x63248  # the last statically found code address region edge

rows = [r for r in csv.reader(open(work + r'\ghidra_export\pointer_tables.csv'))
        if r and r[0] != 'table_address_hex']
tables = collections.defaultdict(list)   # table address -> targets
for addr, idx, target, valid in rows:
    tables[int(addr, 16)].append(int(target, 16))

code_tables = {t: tgts for t, tgts in tables.items() if t < CODE_END}
into_data = [v for tgts in code_tables.values() for v in tgts if v >= CODE_END]
into_code = [v for tgts in code_tables.values() for v in tgts if v < CODE_END]
print('pointer tables in the code region: %d (targets: %d -> code, %d -> DATA region)'
      % (len(code_tables), len(into_code), len(into_data)))

banks = collections.Counter(v >> 16 for v in into_data)
print('data pointers by 64KB bank: ' + ', '.join('%02X0000: %d' % (b, n) for b, n in sorted(banks.items())))

# tables whose targets all live in the data region: pure design tables
pure = [(t, len(tgts), min(tgts), max(tgts)) for t, tgts in code_tables.items()
        if tgts and all(v >= CODE_END for v in tgts)]
pure.sort(key=lambda p: -p[1])
print('pure design tables (all targets in data): %d; the ten largest:' % len(pure))
for t, n, lo, hi in pure[:10]:
    print('  table @%06X: %d pointers -> %06X-%06X' % (t, n, lo, hi))
