"""Saves /wofch with retries."""

import time
import urllib.request

for attempt in range(8):
    time.sleep(12)
    try:
        with urllib.request.urlopen(urllib.request.Request(
                'http://127.0.0.1:8089/save_program?program=%2Fwofch'), timeout=180) as r:
            print(r.read().decode(errors='replace'))
        break
    except Exception as e:
        print('save attempt %d: %s' % (attempt + 1, e))
