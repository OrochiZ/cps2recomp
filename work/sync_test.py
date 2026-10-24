"""Syncs /Test with the latest routine map (safe import), then saves both programs."""

import json
import urllib.request

body = {'script_name': 'ImportStaticMap.java',
        'args': ('--safe '
                 '--routines G:/EmuSrc/cps2recomp/work/wofj/ghidra_export/routines.csv '
                 '--code G:/EmuSrc/cps2recomp/work/wofj/ghidra_export/code_covered.csv'),
        'timeout_seconds': 1800, 'capture_output': True}
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_ghidra_script?program=%2FTest',
    data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=1900) as r:
    out = r.read().decode(errors='replace')
print([l for l in out.splitlines()
       if any(k in l for k in ('tagged', 'Failed', 'count now', 'Program: /', 'error:'))])
for prog in ('%2FTest', '%2FBasePreImp'):
    with urllib.request.urlopen(urllib.request.Request(
            'http://127.0.0.1:8089/save_program?program=' + prog), timeout=120) as r:
        print(r.read().decode(errors='replace'))
