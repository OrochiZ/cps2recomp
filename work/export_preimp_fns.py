"""Read-only: dumps BasePreImp's function entries (with whether they carry a cps2recomp tag)
to a CSV, for the reverse-flow comparison."""

import json
import urllib.request

code = '''
StringBuilder sb = new StringBuilder("entry,has_cps2recomp_tag\\n");
for (ghidra.program.model.listing.Function f :
     currentProgram.getFunctionManager().getFunctions(true)) {
    boolean tagged = false;
    for (ghidra.program.model.listing.FunctionTag t : f.getTags()) {
        if (t.getName().startsWith("cps2recomp")) { tagged = true; break; }
    }
    sb.append(String.format("%06X,%d%n", f.getEntryPoint().getOffset(), tagged ? 1 : 0));
}
java.nio.file.Files.write(
    java.nio.file.Paths.get("G:/EmuSrc/cps2recomp/work/wofj/ghidra_export/basepreimp_functions.csv"),
    sb.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));
println("functions written: " + (sb.toString().split("\\n").length - 1));
'''
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_script_inline?program=%2FBasePreImp',
    data=json.dumps({'code': code, 'args': ''}).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=300) as r:
    out = r.read().decode(errors='replace')
print([l for l in out.splitlines() if 'functions written' in l or 'error:' in l])
