"""Why do the 71 case-labelled heads fail createFunction? Namespaces + a rolled-back test."""

import json
import urllib.request

code = '''
int shown = 0;
for (java.util.Iterator<ghidra.program.model.listing.Bookmark> it =
         currentProgram.getBookmarkManager().getBookmarksIterator("NOTE"); it.hasNext(); ) {
    ghidra.program.model.listing.Bookmark b = it.next();
    if (!"cps2recomp Function Failed".equals(b.getCategory())) continue;
    ghidra.program.model.symbol.Symbol[] syms =
        currentProgram.getSymbolTable().getSymbols(b.getAddress());
    if (shown < 6) {
        StringBuilder sb = new StringBuilder();
        for (ghidra.program.model.symbol.Symbol s : syms) {
            sb.append(" [").append(s.getName()).append(" ns=")
                .append(s.getParentSymbol().getName(true)).append("]");
        }
        println(String.format("%06X:%s", b.getAddress().getOffset(), sb));
        shown++;
    }
}
// rolled-back test: can an explicit name create a function at 0x4788?
int tx = currentProgram.startTransaction("test");
try {
    ghidra.program.model.listing.Function f =
        createFunction(toAddr(0x4788L), "sub_004788");
    println("explicit-name create at 004788: " + (f != null && !f.isDeleted() ? "OK" : "FAILED"));
}
catch (Exception e) {
    println("explicit-name create threw: " + e);
}
finally {
    currentProgram.endTransaction(tx, false);  // rollback: no change kept
}
'''
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_script_inline?program=%2FBasePreImp',
    data=json.dumps({'code': code, 'args': ''}).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=300) as r:
    out = r.read().decode(errors='replace')
for l in out.splitlines():
    s = l.strip()
    if (len(s) > 7 and s[0] in '0123456789ABCDEF' and s[6] == ':') or 'create' in s.lower():
        print(s[:200])
