"""Runs JumpTableOneShot on /BasePreImp through the bridge (dry-run first, then real + save)."""

import json
import sys
import urllib.request

base = 'http://127.0.0.1:8089'
dry = '--dry-run' in sys.argv
body = {'script_name': 'JumpTableOneShot.java',
        'args': '--edges D:/Test/FbaSrc/bin/wofj_edge_hit.edge' + (' --dry-run' if dry else ''),
        'timeout_seconds': 1800, 'capture_output': True}
req = urllib.request.Request(
    base + '/run_ghidra_script?program=%2FBasePreImp',
    data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=1900) as r:
    print(r.read().decode(errors='replace')[-3000:])
if not dry:
    with urllib.request.urlopen(urllib.request.Request(
            base + '/save_program?program=%2FBasePreImp'), timeout=120) as r:
        print(r.read().decode(errors='replace'))
