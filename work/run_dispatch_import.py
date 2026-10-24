"""Runs ImportDispatchRefs on /Test through the bridge (dry-run first, then real + save)."""

import json
import sys
import urllib.request

base = 'http://127.0.0.1:8089'
args = ('--edges D:/Test/FbaSrc/bin/wofj_edge_hit.edge '
        + ('--dry-run' if '--dry-run' in sys.argv else '')).strip()
body = {'script_name': 'ImportDispatchRefs.java', 'args': args,
        'timeout_seconds': 1800, 'capture_output': True}
req = urllib.request.Request(
    base + '/run_ghidra_script?program=%2FBasePreImp',
    data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=1900) as r:
    out = r.read().decode(errors='replace')
print(out[-2500:])
if '--dry-run' not in sys.argv:
    with urllib.request.urlopen(urllib.request.Request(
            base + '/save_program?program=%2FBasePreImp'), timeout=120) as r:
        print(r.read().decode(errors='replace'))
