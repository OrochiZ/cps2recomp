"""Reads /Test's patched page 0x7000-0x7FFF and diffs it against the original program.bin."""

import json
import struct
import urllib.request

base = 'http://127.0.0.1:8089'
code = '''
StringBuilder sb = new StringBuilder();
for (long a = 0x7000; a < 0x8000; a += 16) {
    sb.append(String.format("%04X", a));
    for (long b = a; b < a + 16; b += 4) {
        sb.append(String.format(" %08X", currentProgram.getMemory().getInt(toAddr(b)) & 0xffffffffL));
    }
    sb.append('\\n');
}
print(sb.toString());
'''
req = urllib.request.Request(
    base + '/run_script_inline?program=%2FTest',
    data=json.dumps({'code': code, 'args': ''}).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=300) as r:
    out = r.read().decode(errors='replace')

theirs = {}
for line in out.splitlines():
    parts = line.split()
    if len(parts) == 5 and len(parts[0]) == 4:
        try:
            theirs[int(parts[0], 16)] = [int(v, 16) for v in parts[1:]]
        except ValueError:
            pass

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
diff_bytes = []
for base_addr, words in sorted(theirs.items()):
    for i, w in enumerate(words):
        a = base_addr + i * 4
        orig = struct.unpack_from('>I', mem, a)[0]
        if w != orig:
            diff_bytes.append((a, orig, w))

print('differing longwords in 0x7000-0x7FFF: %d' % len(diff_bytes))
runs = []
for a, o, t in diff_bytes:
    if runs and a - runs[-1][1] <= 4:
        runs[-1][1] = a
    else:
        runs.append([a, a])
print('ranges: ' + '; '.join('%04X-%04X' % (r[0], r[1]) for r in runs))

# our static claims that fall inside the patched page
code = set(int(l[1:7], 16) for l in open(r'G:\EmuSrc\cps2recomp\work\wofj\program.lst')
           if l[:1] in ('>', ' ') and len(l) > 7 and l[1] != ' ')
import csv
routines = [int(r[0], 16) for r in csv.reader(open(r'G:\EmuSrc\cps2recomp\work\wofj\ghidra_export\routines.csv'))
            if r and r[0] != 'routine_address_hex']
in_page_code = sorted(a for a in code if 0x7000 <= a < 0x8000)
in_page_routines = sorted(a for a in routines if 0x7000 <= a < 0x8000)
print('static instructions inside the patched page: %d' % len(in_page_code))
print('routine heads inside the patched page: %s' % (', '.join('%06X' % a for a in in_page_routines) or 'none'))
