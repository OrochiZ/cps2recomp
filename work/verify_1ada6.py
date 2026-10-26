"""Verifies the cleanup: is 0x1ADA6 data now, and what does the 0x1AD9E byte-table read?"""

import json
import struct
import urllib.request

code = '''
ghidra.program.model.listing.Instruction i =
    currentProgram.getListing().getInstructionAt(toAddr(0x1ada6L));
println("instruction at 1ADA6: " + (i == null ? "NO (now data/undefined)" : i.toString()));
ghidra.program.model.listing.Function f =
    currentProgram.getFunctionManager().getFunctionAt(toAddr(0x1ada6L));
println("function at 1ADA6: " + (f == null ? "NO" : f.getName()));
'''
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_script_inline?program=%2Fwofch',
    data=json.dumps({'code': code, 'args': ''}).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=300) as r:
    out = r.read().decode(errors='replace')
print('\n'.join(l for l in out.splitlines() if '1ADA6' in l or 'error' in l.lower()))

ch = open(r'G:\EmuSrc\cps2recomp\work\wofch_program.bin', 'rb').read()
print('byte table at 1ADA6 (8 bytes):', ' '.join('%02X' % b for b in ch[0x1ADA6:0x1ADAE]))
