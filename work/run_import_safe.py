"""Runs ImportStaticMap --safe on /BasePreImp through the bridge (dry-run first)."""

import json
import sys
import urllib.request

dry = '--dry-run' in sys.argv
program = '%2FBasePreImp' if not dry or True else '%2FTest'
body = {
    'script_name': 'ImportStaticMap.java',
    'args': ('--safe '
             '--routines G:/EmuSrc/cps2recomp/work/wofj/ghidra_export/routines.csv '
             '--code G:/EmuSrc/cps2recomp/work/wofj/ghidra_export/code_covered.csv '
             + ('--dry-run' if dry else '')).strip(),
    'timeout_seconds': 1800,
    'capture_output': True,
}
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_ghidra_script?program=%2FBasePreImp',
    data=json.dumps(body).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=1900) as r:
    out = r.read().decode(errors='replace')
print('\n'.join(l for l in out.splitlines()
                if any(k in l for k in ('Program:', 'Routines:', 'Seeds', 'Functions:',
                                        'instructions', 'Failed', 'accepted', 'ERROR',
                                        'error:', 'skipped', 'tagged', 'count now'))))
