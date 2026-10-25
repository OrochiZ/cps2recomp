"""Digs Cps1LevelScript.cs: the level script command set and interpreter."""

import re

t = open(r'G:\wof\wt1\wof_cs\src\Cps1LevelScript.cs', encoding='utf-8', errors='replace').read()
print('Cps1LevelScript.cs: %d lines, %d bytes' % (t.count('\n'), len(t)))
methods = re.findall(r'(?:public|private|internal|protected)\s+(?:static\s+)?[\w<>\[\]]+\s+([\w\u4e00-\u9fff_0-9]+)\s*\(', t)
uniq = list(dict.fromkeys(methods))
print('methods (%d):' % len(uniq))
for m in uniq[:40]:
    print('  ', m)

# the 命令表 mentions, with context
print('\n--- 命令表/脚本命令 contexts ---')
for m in re.finditer(r'命令表|脚本命令|脚本解释', t):
    ls = t.rfind('\n', 0, m.start())
    le = t.find('\n', m.end())
    print('  ' + t[ls:le].strip()[:150])
