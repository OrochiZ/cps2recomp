"""Fills /wofch in Ghidra: routines+coverage (ImportStaticMap --safe), jump tables
(JumpTableOneShot), then saves."""

import json
import time
import urllib.request

base = 'http://127.0.0.1:8089'
E = 'G:/EmuSrc/cps2recomp/work/wofch/ghidra_export/'
for script, args in (
    ('ImportStaticMap.java', '--safe --routines %sroutines.csv --code %scode_covered.csv' % (E, E)),
    ('JumpTableOneShot.java', '--tables %sjump_tables_static.csv' % E),
):
    body = {'script_name': script, 'args': args, 'timeout_seconds': 1800, 'capture_output': True}
    req = urllib.request.Request(base + '/run_ghidra_script?program=%2Fwofch',
        data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=1900) as r:
        out = r.read().decode(errors='replace')
    keep = [l for l in out.splitlines()
            if any(k in l for k in ('Program: /', 'Functions:', 'applied:', 'tagged:',
                                    'error:', 'COMPLETED'))]
    print(script, '->', keep[-2:] if keep else 'NO OUTPUT')
    time.sleep(6)

for attempt in range(8):
    time.sleep(10)
    try:
        with urllib.request.urlopen(urllib.request.Request(
                base + '/save_program?program=%2Fwofch'), timeout=180) as r:
            print(r.read().decode(errors='replace'))
        break
    except Exception as e:
        print('save attempt %d: %s' % (attempt + 1, e))
