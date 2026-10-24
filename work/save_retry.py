"""Retries saving /BasePreImp until Ghidra releases its analysis transaction."""

import time
import urllib.request

for attempt in range(6):
    time.sleep(10)
    try:
        with urllib.request.urlopen(urllib.request.Request(
                'http://127.0.0.1:8089/save_program?program=%2FBasePreImp'), timeout=120) as r:
            print(r.read().decode(errors='replace'))
        break
    except Exception as e:
        print('attempt %d: %s' % (attempt + 1, e))
