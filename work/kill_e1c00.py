"""Removes the leftover body-less function at 0xE1C00 (tags first, then symbol)."""

import json
import urllib.request

code = '''
ghidra.program.model.listing.Function f =
    currentProgram.getFunctionManager().getFunctionAt(toAddr(0xe1c00L));
if (f == null) {
    println("no function at E1C00: done");
}
else {
    println("function at E1C00 exists; body=" + f.getBody().getNumAddresses());
    int tx = currentProgram.startTransaction("Remove E1C00 function");
    boolean commit = false;
    try {
        for (ghidra.program.model.listing.FunctionTag t : f.getTags()) {
            f.removeTag(t.getName());
        }
        try {
            new ghidra.app.cmd.function.DeleteFunctionCmd(f.getEntryPoint()).applyTo(currentProgram);
            println("DeleteFunctionCmd ok");
        }
        catch (Exception e) {
            println("DeleteFunctionCmd failed: " + e);
            currentProgram.getSymbolTable().removeSymbolSpecial(f.getSymbol());
            println("symbol removed via SymbolTable");
        }
        commit = currentProgram.getFunctionManager().getFunctionAt(toAddr(0xe1c00L)) == null;
        println("function still present after attempts: " + !commit);
    }
    finally {
        currentProgram.endTransaction(tx, commit);
    }
}
'''
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_script_inline?program=%2FTest',
    data=json.dumps({'code': code, 'args': ''}).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=300) as r:
    out = r.read().decode(errors='replace')
print('\n'.join(l for l in out.splitlines() if any(k in l for k in
      ('E1C00', 'ok', 'failed', 'removed', 'present', 'ERROR'))))
req = urllib.request.Request('http://127.0.0.1:8089/save_program?program=%2FTest')
with urllib.request.urlopen(req, timeout=120) as r:
    print(r.read().decode(errors='replace'))
