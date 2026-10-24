"""Reads /Test's patched longword at 0x72EC and a little around it."""

import json
import urllib.request

code = '''
println(String.format("@72E8: %08X", currentProgram.getMemory().getInt(toAddr(0x72e8L)) & 0xffffffffL));
println(String.format("@72EC: %08X", currentProgram.getMemory().getInt(toAddr(0x72ecL)) & 0xffffffffL));
println(String.format("@72F0: %08X", currentProgram.getMemory().getInt(toAddr(0x72f0L)) & 0xffffffffL));
'''
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_script_inline?program=%2FTest',
    data=json.dumps({'code': code, 'args': ''}).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=120) as r:
    print(r.read().decode(errors='replace'))
