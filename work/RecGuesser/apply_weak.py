"""Applies the 8 weak-validated tables (targets decode but sit in unreached code), and
collects their targets as new entry candidates for the recomp side."""

import csv
import json
import os
import re
import struct
import sys
import time
import urllib.request

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import m68k  # noqa: E402

work = os.path.join(root, 'work', 'wofj')
mem = open(os.path.join(work, 'program.bin'), 'rb').read()
LIMIT = 0x100000

decoded = set()
text = {}
for l in open(os.path.join(work, 'program.lst'), errors='replace'):
    m = re.match(r'[ >]([0-9A-F]{6})  (.*)', l.rstrip())
    if m:
        a = int(m.group(1), 16)
        decoded.add(a)
        text[a] = m.group(2).split(';')[0].strip()

applied = set()
for name in ('jump_tables.csv', 'jump_tables_static.csv'):
    for r in csv.reader(open(os.path.join(work, 'ghidra_export', name))):
        if r and r[0] != 'site_hex':
            applied.add(int(r[0], 16))


def sext16(w):
    return w - 0x10000 if w >= 0x8000 else w


def weak_targets(base):
    for kind, step in ((0, 2), (1, 4)):
        if kind == 1 and base & 3:
            continue
        out, a = [], base
        while a + step <= LIMIT:
            t = (struct.unpack_from('>I', mem, a)[0] if kind
                 else base + sext16(struct.unpack_from('>H', mem, a)[0]))
            if t & 1 or not 0x400 <= t < LIMIT or m68k.decode(mem, t).text == '?':
                break
            out.append((a, t))
            a += step
        if len(out) >= 2:
            return kind, out
    return 0, []


rows = []
new_code = set()
for a in range(0x400, LIMIT - 4, 2):
    if mem[a] != 0x4E or mem[a + 1] not in (0xFB, 0xBB) or a in applied or a not in decoded:
        continue
    m = re.match(r'(?:jmp|jsr) \$([0-9A-F]+)\(pc,', text.get(a, ''))
    if not m:
        continue
    base = int(m.group(1), 16)
    kind, entries = weak_targets(base)
    if len(entries) >= 2 and any(t not in decoded for _, t in entries):
        rows.append(['%06X' % a, '%06X' % base, kind, len(entries)])
        new_code.update(t for _, t in entries if t not in decoded)

path = os.path.join(work, 'ghidra_export', 'jump_tables_weak.csv')
with open(path, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['site_hex', 'base_hex', 'kind', 'entries_matched'])
    w.writerows(rows)
print('weak tables: %d; their targets outside the decoded set (entry candidates): %d'
      % (len(rows), len(new_code)))
print(', '.join('%06X' % t for t in sorted(new_code)[:30]))

body = {'script_name': 'JumpTableOneShot.java',
        'args': '--tables G:/EmuSrc/cps2recomp/work/wofj/ghidra_export/jump_tables_weak.csv',
        'timeout_seconds': 1800, 'capture_output': True}
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_ghidra_script?program=%2FBasePreImp',
    data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=1900) as r:
    out = r.read().decode(errors='replace')
print([l for l in out.splitlines() if any(k in l for k in ('tables:', 'applied:', 'error:'))])
for attempt in range(6):
    time.sleep(8)
    try:
        with urllib.request.urlopen(urllib.request.Request(
                'http://127.0.0.1:8089/save_program?program=%2FBasePreImp'), timeout=120) as r:
            print(r.read().decode(errors='replace'))
        break
    except Exception as e:
        print('save attempt %d: %s' % (attempt + 1, e))
