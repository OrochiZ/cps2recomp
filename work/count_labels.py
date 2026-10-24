"""Read-only: count the csharp_ labels and cps2recomp tags in /Test."""

import json
import urllib.request

code = '''
int csharp = 0, tagged = 0, hand = 0;
for (ghidra.program.model.listing.Function f :
     currentProgram.getFunctionManager().getFunctions(true)) {
    boolean has = false;
    for (ghidra.program.model.listing.FunctionTag t : f.getTags()) {
        if (t.getName().startsWith("cps2recomp")) has = true;
    }
    if (has) tagged++; else hand++;
}
ghidra.program.model.symbol.SymbolIterator it =
    currentProgram.getSymbolTable().getSymbolIterator();
while (it.hasNext()) {
    if (it.next().getName().startsWith("csharp_")) csharp++;
}
println("functions: " + currentProgram.getFunctionManager().getFunctionCount()
    + " = " + tagged + " cps2recomp-tagged + " + hand + " hand-only");
println("csharp_ labels: " + csharp);
'''
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_script_inline?program=%2FTest',
    data=json.dumps({'code': code, 'args': ''}).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=300) as r:
    out = r.read().decode(errors='replace')
print('\n'.join(l for l in out.splitlines() if 'labels' in l or 'functions:' in l or 'error:' in l))
