"""Read-only: if the static map were imported into /BasePreImp, how much lands on holes
(undefined bytes) vs defined data vs existing instructions?"""

import json
import urllib.request

code = '''
java.util.List<String> code = java.nio.file.Files.readAllLines(
    java.nio.file.Paths.get("G:/EmuSrc/cps2recomp/work/wofj/ghidra_export/code_covered.csv"));
java.util.List<String> routines = java.nio.file.Files.readAllLines(
    java.nio.file.Paths.get("G:/EmuSrc/cps2recomp/work/wofj/ghidra_export/routines.csv"));
int insn = 0, data = 0, undef = 0, other = 0;
for (int i = 1; i < code.size(); i++) {
    String a = code.get(i).split(",")[0].trim();
    ghidra.program.model.address.Address ad = toAddr(Long.parseLong(a, 16));
    if (currentProgram.getListing().getInstructionContaining(ad) != null) insn++;
    else if (currentProgram.getListing().getDataContaining(ad) != null) data++;
    else undef++;
}
int haveFn = 0, noFn = 0;
for (int i = 1; i < routines.size(); i++) {
    String a = routines.get(i).split(",")[0].trim();
    if (currentProgram.getFunctionManager().getFunctionAt(toAddr(Long.parseLong(a, 16))) != null)
        haveFn++;
    else
        noFn++;
}
println("BasePreImp against the static map:");
println("  code addresses: instruction already there: " + insn
    + "  defined data (CONFLICT): " + data + "  undefined hole (fillable): " + undef
    + "  other: " + other);
println("  routine heads: function exists: " + haveFn + "  no function: " + noFn);
'''
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_script_inline?program=%2FBasePreImp',
    data=json.dumps({'code': code, 'args': ''}).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=600) as r:
    out = r.read().decode(errors='replace')
print('\n'.join(l for l in out.splitlines() if 'BasePreImp' in l or 'code addresses' in l
               or 'routine heads' in l or 'ERROR' in l or 'error:' in l))
