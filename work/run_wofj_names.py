"""Runs ImportWofjNames on /wofch, then saves."""

import json
import time
import urllib.request

base = 'http://127.0.0.1:8089'
body = {'script_name': 'ImportWofjNames.java',
        'args': '--matches G:/EmuSrc/cps2recomp/work/wofch_matches.csv',
        'timeout_seconds': 1800, 'capture_output': True}
req = urllib.request.Request(
    base + '/run_ghidra_script?program=%2Fwofch',
    data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=1900) as r:
    out = r.read().decode(errors='replace')
print([l for l in out.splitlines()
       if any(k in l for k in ('Program: /', 'matches:', 'labels:', 'error:', 'COMPLETED'))])
for attempt in range(6):
    time.sleep(8)
    try:
        with urllib.request.urlopen(urllib.request.Request(
                base + '/save_program?program=%2Fwofch'), timeout=120) as r:
            print(r.read().decode(errors='replace'))
        break
    except Exception as e:
        print('save attempt %d: %s' % (attempt + 1, e))
