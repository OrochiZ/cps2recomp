"""Runs ImportCsharpMap on /Test through the bridge (dry-run first, then real + save)."""

import json
import sys
import urllib.request

base = 'http://127.0.0.1:8089'
args = ('--claims G:/EmuSrc/cps2recomp/work/wofj/ghidra_export/csharp_claims.csv '
        + ('--dry-run' if '--dry-run' in sys.argv else '')).strip()
body = {'script_name': 'ImportCsharpMap.java', 'args': args,
        'timeout_seconds': 1800, 'capture_output': True}
req = urllib.request.Request(
    base + '/run_ghidra_script?program=%2FTest',
    data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=1900) as r:
    out = r.read().decode(errors='replace')
print('\n'.join(l for l in out.splitlines()
                if any(k in l for k in ('Program: /', 'Claims:', 'labels added', 'error:',
                                        'ERROR', 'COMPLETED'))))
if '--dry-run' not in sys.argv:
    req = urllib.request.Request(base + '/save_program?program=%2FTest')
    with urllib.request.urlopen(req, timeout=120) as r:
        print(r.read().decode(errors='replace'))
