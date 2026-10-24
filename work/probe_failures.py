"""Read-only: the 71 failed function heads — what symbols live at those addresses?"""

import json
import urllib.request

code = '''
int n = 0, withColons = 0;
StringBuilder sb = new StringBuilder();
for (java.util.Iterator<ghidra.program.model.listing.Bookmark> it =
         currentProgram.getBookmarkManager().getBookmarksIterator("NOTE"); it.hasNext(); ) {
    ghidra.program.model.listing.Bookmark b = it.next();
    if (!"cps2recomp Function Failed".equals(b.getCategory())) {
        continue;
    }
    n++;
    ghidra.program.model.symbol.Symbol[] syms =
        currentProgram.getSymbolTable().getSymbols(b.getAddress());
    StringBuilder names = new StringBuilder();
    for (ghidra.program.model.symbol.Symbol s : syms) {
        names.append(" [").append(s.getName()).append(s.isPrimary() ? "*" : "").append("]");
        if (s.getName().contains("::")) withColons++;
    }
    if (n <= 12) {
        sb.append(String.format("%06X:%s%n", b.getAddress().getOffset(), names));
    }
}
println("failed heads: " + n + "; of those, symbols containing '::': " + withColons);
print(sb.toString());
'''
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_script_inline?program=%2FBasePreImp',
    data=json.dumps({'code': code, 'args': ''}).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=300) as r:
    out = r.read().decode(errors='replace')
for l in out.splitlines():
    s = l.strip()
    if 'failed heads' in s or (len(s) > 7 and s[0] in '0123456789ABCDEF' and s[6] == ':'):
        print(s[:160])
