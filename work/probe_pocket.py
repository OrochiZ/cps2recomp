"""Read-only: how far did the bad 0xE1C00 pocket's disassembly spread in /Test?"""

import json
import urllib.request

code = '''
ghidra.program.model.address.AddressSet set =
    new ghidra.program.model.address.AddressSet(toAddr(0xe1c00L), toAddr(0xfffffL));
int insns = 0; long lo = -1, hi = -1;
for (ghidra.program.model.listing.Instruction i :
     currentProgram.getListing().getInstructions(set, true)) {
    insns++;
    if (lo < 0) lo = i.getAddress().getOffset();
    hi = i.getAddress().getOffset();
}
int funcs = 0;
for (ghidra.program.model.listing.Function f :
     currentProgram.getFunctionManager().getFunctions(true)) {
    long e = f.getEntryPoint().getOffset();
    if (e >= 0xe1c00L) { funcs++; println("  function at " + String.format("%06X", e)); }
}
println("instructions >= E1C00: " + insns + "  range " +
    String.format("%06X-%06X", lo, hi) + "  functions: " + funcs);
'''
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_script_inline?program=%2FTest',
    data=json.dumps({'code': code, 'args': ''}).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=300) as r:
    out = r.read().decode(errors='replace')
print('\n'.join(l for l in out.splitlines() if l.startswith(('  ', 'instructions'))))
