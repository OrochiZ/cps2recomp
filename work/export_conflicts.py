"""Read-only: dumps the 885 code-vs-data conflicts between BasePreImp and the static map
into a review CSV (address, static tier, what BasePreImp has there)."""

import csv
import json
import urllib.request

code = '''
java.util.List<String> rows = java.nio.file.Files.readAllLines(
    java.nio.file.Paths.get("G:/EmuSrc/cps2recomp/work/wofj/ghidra_export/code_covered.csv"));
java.util.List<String> rt = java.nio.file.Files.readAllLines(
    java.nio.file.Paths.get("G:/EmuSrc/cps2recomp/work/wofj/ghidra_export/routines.csv"));
java.util.Map<Long, Integer> headExec = new java.util.HashMap<>();
for (int i = 1; i < rt.size(); i++) {
    String[] p = rt.get(i).split(",");
    headExec.put(Long.parseLong(p[0].trim(), 16),
        "1".equals(p[1].trim()) ? 1 : 0);
}
java.util.Set<Long> ran = new java.util.HashSet<>();
try {
    byte[] bit = java.nio.file.Files.readAllBytes(
        java.nio.file.Paths.get("D:/Test/FbaSrc/bin/wofj_pc_hit.bit"));
    for (long a = 0; a + 3 < bit.length * 8L; a += 2) {
        if ((bit[(int)(a >> 3)] >> (a & 7) & 1) != 0) ran.add(a);
    }
}
catch (Exception e) { println("bitmap unreadable: " + e); }
StringBuilder sb = new StringBuilder();
for (int i = 1; i < rows.size(); i++) {
    String[] p = rows.get(i).split(",");
    long v = Long.parseLong(p[0].trim(), 16);
    ghidra.program.model.address.Address ad = toAddr(v);
    ghidra.program.model.listing.Data d = currentProgram.getListing().getDataContaining(ad);
    if (d == null) continue;
    Integer he = headExec.get(v);
    String tier = ran.contains(v) ? "executed"
        : (he != null && he == 1 ? "routine-head" : "static");
    sb.append(String.format("%06X,%s,%s,%s,%d%n", v, tier,
        "1".equals(p[1].trim()) ? "yes" : "no",
        d.getDataType().getName().replace(',', ' '),
        ad.subtract(d.getAddress())));
}
java.nio.file.Files.write(
    java.nio.file.Paths.get("G:/EmuSrc/cps2recomp/work/wofj/ghidra_export/basepreimp_conflicts.csv"),
    sb.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));
println("wrote conflicts: " + sb.toString().split("\\n").length);
'''
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_script_inline?program=%2FBasePreImp',
    data=json.dumps({'code': code, 'args': ''}).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=600) as r:
    out = r.read().decode(errors='replace')
print('\n'.join(l for l in out.splitlines() if 'wrote' in l or 'unreadable' in l or 'ERROR' in l))
