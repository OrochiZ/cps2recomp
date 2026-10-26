"""Block-level identity map of wofj vs wofch: per-4KB-block identical ratio, plus the list
of contiguous >=1KB perfectly-identical stretches (untouched code/data)."""

work = r'G:\EmuSrc\cps2recomp\work'
jf = open(work + r'\wofj\program.bin', 'rb').read()
ch = open(work + r'\wofch_program.bin', 'rb').read()
LIMIT = 0x100000

# per-4KB identical ratio, printed as a bank map (64 banks of 16KB)
BANK = 0x4000
print('identical-ratio per 16KB bank (each digit = one 4KB block, % identical /10):')
for bank in range(0, LIMIT, BANK * 4):
    row = []
    for blk in range(bank, bank + BANK * 4, 0x1000):
        same = sum(1 for i in range(blk, blk + 0x1000) if jf[i] == ch[i])
        row.append('%X' % (same * 10 // 0x1000))
    print('  %06X: %s' % (bank, ''.join(row)))

# contiguous perfectly-identical stretches >= 1KB
runs = []
i = 0
while i < LIMIT:
    if jf[i] == ch[i]:
        j = i
        while j < LIMIT and jf[j] == ch[j]:
            j += 1
        if j - i >= 1024:
            runs.append((i, j))
        i = j
    else:
        i += 1
total = sum(hi - lo for lo, hi in runs)
print('\nperfectly identical stretches >= 1KB: %d, totalling %d bytes (%.0f%% of the ROM)'
      % (len(runs), total, 100.0 * total / LIMIT))
for lo, hi in runs[:20]:
    print('  %06X-%06X  %5d bytes' % (lo, hi, hi - lo))
