"""Runs JumpTableOneShot --tables on /BasePreImp (dry-run first, then real + save)."""

import json
import sys
import urllib.request

base = 'http://127.0.0.1:8089'
dry = '--dry-run' in sys.argv
body = {'script_name': 'JumpTableOneShot.java',
        'args': ('--tables G:/EmuSrc/cps2recomp/work/wofj/ghidra_export/jump_tables.csv'
                 + (' --dry-run' if dry else '')),
        'timeout_seconds': 1800, 'capture_output': True}
req = urllib.request.Request(
    base + '/run_ghidra_script?program=%2FBasePreImp',
    data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=1900) as r:
    out = r.read().decode(errors='replace')
keep = [l for l in out.splitlines()
        if any(k in l for k in ('Program: /', 'tables:', 'applied:', 'error:', 'COMPLETED'))]
print('\n'.join(keep) if keep else out[-1500:])
if not dry:
    with urllib.request.urlopen(urllib.request.Request(
            base + '/save_program?program=%2FBasePreImp'), timeout=120) as r:
        print(r.read().decode(errors='replace'))
