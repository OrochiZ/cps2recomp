"""Short probe against the Ghidra bridge: verify /Test's bytes match our program.bin layout."""

import json
import urllib.request

base = 'http://127.0.0.1:8089'
code = '''
println(currentProgram.getDomainFile().getPathname());
println(String.format("vec@000004: %08X",
    currentProgram.getMemory().getLong(toAddr(0x4L)) & 0xffffffffL));
println(String.format("word@633FA: %08X",
    currentProgram.getMemory().getInt(toAddr(0x633faL)) & 0xffffffffL));
println(String.format("word@6324A: %08X",
    currentProgram.getMemory().getInt(toAddr(0x6324aL)) & 0xffffffffL));
'''
req = urllib.request.Request(
    base + '/run_script_inline?program=%2FTest',
    data=json.dumps({'code': code, 'args': ''}).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=120) as r:
    print(r.read().decode(errors='replace'))
