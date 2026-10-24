"""Re-runs JumpTableOneShot over ALL three table CSVs (now with switch registration),
then saves with retry."""

import json
import time
import urllib.request

base = 'http://127.0.0.1:8089'
total = 0
for name in ('jump_tables.csv', 'jump_tables_static.csv', 'jump_tables_weak.csv'):
    body = {'script_name': 'JumpTableOneShot.java',
            'args': '--tables G:/EmuSrc/cps2recomp/work/wofj/ghidra_export/' + name,
            'timeout_seconds': 1800, 'capture_output': True}
    req = urllib.request.Request(
        base + '/run_ghidra_script?program=%2FBasePreImp',
        data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=1900) as r:
        out = r.read().decode(errors='replace')
    line = [l for l in out.splitlines()
            if 'applied:' in l or 'error:' in l or 'SWITCH-REGISTERED' in l]
    print(name, '->', line[-1] if line else 'NO OUTPUT')
    time.sleep(5)

for attempt in range(8):
    time.sleep(10)
    try:
        with urllib.request.urlopen(urllib.request.Request(
                base + '/save_program?program=%2FBasePreImp'), timeout=180) as r:
            print(r.read().decode(errors='replace'))
        break
    except Exception as e:
        print('save attempt %d: %s' % (attempt + 1, e))
