"""Full comparison of /Test's ROM against both the Japan (wofj) and World (wof) programs,
plus /Test's memory-block layout. Saves the page hashes for reuse."""

import json
import struct
import urllib.request

base = 'http://127.0.0.1:8089'
code = '''
StringBuilder blocks = new StringBuilder("BLOCKS:");
for (ghidra.program.model.mem.MemoryBlock b : currentProgram.getMemory().getBlocks()) {
    blocks.append(String.format("\\n%s %08X-%08X %s%s", b.getName(),
        b.getStart().getOffset(), b.getEnd().getOffset(),
        b.isRead() ? "R" : "-", b.isExecute() ? "X" : "-"));
}
println(blocks.toString());
StringBuilder sb = new StringBuilder();
for (long p = 0; p < 0x100000; p += 0x1000) {
    long h = 0x811c9dc5L;
    for (long a = p; a < p + 0x1000; a += 4) {
        h ^= currentProgram.getMemory().getInt(toAddr(a)) & 0xffffffffL;
        h = (h * 0x01000193L) & 0xffffffffL;
    }
    sb.append(String.format("%03X %08X", p >>> 12, h)).append('\\n');
}
print(sb.toString());
'''
req = urllib.request.Request(
    base + '/run_script_inline?program=%2FTest',
    data=json.dumps({'code': code, 'args': ''}).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=600) as r:
    out = r.read().decode(errors='replace')

blocks = [l.strip() for l in out.splitlines() if l.startswith(('BLOCKS:', 'ram ', 'rom', 'RAM', 'ROM'))
          or ' -' in l and any(c in l for c in ('R', 'X')) and l[:1].isalpha()]
inblocks = False
for l in out.splitlines():
    if l.startswith('BLOCKS:'):
        inblocks = True
        print(l)
        continue
    if inblocks:
        if ' ' in l and '-' in l:
            print(l)
        else:
            inblocks = False

pages = {}
for line in out.splitlines():
    parts = line.split()
    if len(parts) == 2 and len(parts[0]) == 3:
        try:
            pages[int(parts[0], 16)] = int(parts[1], 16)
        except ValueError:
            pass
json.dump(pages, open(r'G:\EmuSrc\cps2recomp\work\bridge_test_pages.json', 'w'))

for name in ('wofj', 'wof'):
    mem = open(r'G:\EmuSrc\cps2recomp\work\%s\program.bin' % name, 'rb').read()
    diff = []
    for p in range(0x100000 // 0x1000):
        h = 0x811c9dc5
        for a in range(p * 0x1000, (p + 1) * 0x1000, 4):
            h = ((h ^ struct.unpack_from('>I', mem, a)[0]) * 0x01000193) & 0xffffffff
        if pages.get(p) != h:
            diff.append(p)
    print('%s: %d/256 pages differ' % (name, len(diff)))
