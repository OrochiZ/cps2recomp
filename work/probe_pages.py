"""Page-by-page checksum of /Test's ROM vs our program.bin, via the Ghidra bridge."""

import json
import struct
import urllib.request

base = 'http://127.0.0.1:8089'
code = '''
long mismatches = 0;
StringBuilder sb = new StringBuilder();
try {
    for (long p = 0; p < 0x100000; p += 0x1000) {
        long h = 0x811c9dc5L;
        for (long a = p; a < p + 0x1000; a += 4) {
            long v = currentProgram.getMemory().getInt(toAddr(a)) & 0xffffffffL;
            h ^= v;
            h = (h * 0x01000193L) & 0xffffffffL;
        }
        sb.append(String.format("%03X %08X", p >>> 12, h)).append('\\n');
    }
    print(sb.toString());
} catch (Exception e) {
    println("FAILED at read: " + e);
}
'''
req = urllib.request.Request(
    base + '/run_script_inline?program=%2FTest',
    data=json.dumps({'code': code, 'args': ''}).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=600) as r:
    out = r.read().decode(errors='replace')

pages = {}
for line in out.splitlines():
    parts = line.split()
    if len(parts) == 2 and len(parts[0]) == 3:
        try:
            pages[int(parts[0], 16)] = int(parts[1], 16)
        except ValueError:
            pass

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
diff = []
for p in range(0x100000 // 0x1000):
    h = 0x811c9dc5
    for a in range(p * 0x1000, (p + 1) * 0x1000, 4):
        h = ((h ^ struct.unpack_from('>I', mem, a)[0]) * 0x01000193) & 0xffffffff
    if p not in pages:
        print('bridge returned %d pages; missing page %03X' % (len(pages), p))
        break
    if pages[p] != h:
        diff.append(p)

print('pages compared: %d, differing: %d' % (len(pages), len(diff)))
if diff:
    print('first differing pages (4KB each): ' + ', '.join('%03X' % p for p in diff[:24]))
    # contiguous runs
    runs = []
    for p in diff:
        if runs and p == runs[-1][1] + 1:
            runs[-1][1] = p
        else:
            runs.append([p, p])
    print('differing ranges: ' + '; '.join('%03X000-%03XFFF' % (r[0], r[1]) for r in runs))
