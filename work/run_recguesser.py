"""Smoke test: RecGuesser --dry-run on /BasePreImp (fully analyzed program, so the dry run
measures how many candidates exist among already-disassembled code)."""

import json
import urllib.request

body = {'script_name': 'RecGuesser.java', 'args': '--limit 100000 --dry-run',
        'timeout_seconds': 1800, 'capture_output': True}
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_ghidra_script?program=%2FBasePreImp',
    data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=1900) as r:
    out = r.read().decode(errors='replace')
keep = [l for l in out.splitlines()
        if any(k in l for k in ('Program:', 'seeds', 'pointer tables', 'after()', 'count now',
                                'error:', 'ERROR', 'COMPLETED'))]
print('\n'.join(keep) if keep else out[-2000:])
