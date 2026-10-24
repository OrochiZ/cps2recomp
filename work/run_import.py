"""Runs ImportStaticMap on /Test through the bridge (dry-run first)."""

import json
import sys
import urllib.request

dry = '--dry-run' in sys.argv
body = {
    'script_name': 'ImportStaticMap.java',
    'args': ('--routines G:/EmuSrc/cps2recomp/work/wofj/ghidra_export/routines.csv '
             '--code G:/EmuSrc/cps2recomp/work/wofj/ghidra_export/code_covered.csv '
             + ('--dry-run' if dry else '')).strip(),
    'timeout_seconds': 1800,
    'capture_output': True,
}
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_ghidra_script?program=%2FTest',
    data=json.dumps(body).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=1900) as r:
    print(r.read().decode(errors='replace'))
