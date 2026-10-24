"""Extracts the functions containing the re-hit rules and the damage-parameter reads."""

import re

t = open(r'G:\wof\wt1\wof_cs\src\Cps1Collision.cs', encoding='utf-8', errors='replace').read()


def enclosing(pos):
    # walk back to the method signature, forward to matching brace
    sig = t.rfind('\n', 0, pos)
    for _ in range(40):
        line = t[sig:t.find('\n', sig)]
        if re.match(r'\s*(?:public|private|internal|protected)', line):
            break
        sig = t.rfind('\n', 0, sig)
    depth, i = 0, t.find('{', sig)
    while i < len(t):
        if t[i] == '{':
            depth += 1
        elif t[i] == '}':
            depth -= 1
            if depth == 0:
                return t[sig:i + 1]
        i += 1
    return None


seen = set()
out = open(r'G:\EmuSrc\cps2recomp\work\hit_core.txt', 'w', encoding='utf-8')
for kw in ('重复命中', 'PLAYER_ATTACK_PARAMETER_TABLE + (uint)'):
    for m in re.finditer(re.escape(kw), t):
        fn = enclosing(m.start())
        if fn and fn[:60] not in seen:
            seen.add(fn[:60])
            name = re.search(r'([^\s]+)\s*\(', fn)
            out.write('\n===== %s (%d chars) =====\n%s\n' % (name.group(1) if name else '?', len(fn), fn))
            print('%s: %d chars' % (name.group(1) if name else '?', len(fn)))
out.close()
