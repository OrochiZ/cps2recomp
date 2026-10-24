"""Surgically removes the bad 0xE1C00 pocket from /Test (the retracted guess)."""

import json
import urllib.request

code = '''
int tx = currentProgram.startTransaction("Remove bad 0xE1C00 pocket");
boolean commit = false;
try {
    currentProgram.getListing().clearCodeUnits(toAddr(0xe1c00L), toAddr(0xe3100L), false);
    println("cleared code units E1C00-E3100");
    ghidra.program.model.listing.Function f =
        currentProgram.getFunctionManager().getFunctionAt(toAddr(0xe1c00L));
    if (f != null) {
        try {
            new ghidra.app.cmd.function.DeleteFunctionCmd(f.getEntryPoint()).applyTo(currentProgram);
            println("removed leftover function at E1C00");
        }
        catch (Exception e) {
            println("function delete failed (continuing): " + e);
        }
    }
    else {
        println("function already gone after the clear");
    }
    ghidra.program.model.address.AddressSet set =
        new ghidra.program.model.address.AddressSet(toAddr(0xe1c00L), toAddr(0xfffffL));
    int n = 0;
    for (ghidra.program.model.listing.Instruction i :
         currentProgram.getListing().getInstructions(set, true)) {
        n++;
    }
    println("instructions >= E1C00 after clear: " + n);
    commit = true;
}
finally {
    currentProgram.endTransaction(tx, commit);
}
'''
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_script_inline?program=%2FTest',
    data=json.dumps({'code': code, 'args': ''}).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=300) as r:
    out = r.read().decode(errors='replace')
print(out)
req = urllib.request.Request('http://127.0.0.1:8089/save_program?program=%2FTest')
with urllib.request.urlopen(req, timeout=120) as r:
    print(r.read().decode(errors='replace'))
