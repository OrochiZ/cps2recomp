"""Second pass: remove failure bookmarks whose address is inside any function."""

import json
import urllib.request

code = '''
int tx = currentProgram.startTransaction("clean stale failure bookmarks 2");
boolean commit = false;
int removed = 0, kept = 0;
try {
    java.util.List<ghidra.program.model.listing.Bookmark> stale = new java.util.ArrayList<>();
    for (java.util.Iterator<ghidra.program.model.listing.Bookmark> it =
             currentProgram.getBookmarkManager().getBookmarksIterator("NOTE"); it.hasNext(); ) {
        ghidra.program.model.listing.Bookmark b = it.next();
        if (!"cps2recomp Function Failed".equals(b.getCategory())) continue;
        if (currentProgram.getFunctionManager().getFunctionContaining(b.getAddress()) != null) {
            stale.add(b);
        }
        else {
            kept++;
        }
    }
    for (ghidra.program.model.listing.Bookmark b : stale) {
        currentProgram.getBookmarkManager().removeBookmark(b);
        removed++;
    }
    println("removed: " + removed + "; genuine failures kept: " + kept);
    commit = true;
}
finally {
    currentProgram.endTransaction(tx, commit);
}
'''
req = urllib.request.Request(
    'http://127.0.0.1:8089/run_script_inline?program=%2FBasePreImp',
    data=json.dumps({'code': code, 'args': ''}).encode(),
    headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=300) as r:
    out = r.read().decode(errors='replace')
print([l for l in out.splitlines() if 'removed:' in l])
req = urllib.request.Request('http://127.0.0.1:8089/save_program?program=%2FBasePreImp')
with urllib.request.urlopen(req, timeout=120) as r:
    print(r.read().decode(errors='replace'))
