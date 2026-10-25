"""Recon of the stage/event script engine: coroutine runtime methods + opcode tables."""

import glob
import re

SRC = r'G:\wof\wt1\wof_cs\src'
for fname in ('Cps1CoroutineScheduler.cs', 'Cps1SystemCoroutineRuntime.cs',
              'Cps1EventObjectRuntime.cs', 'Cps1SceneObjRuntime.cs'):
    p = SRC + '\\' + fname
    try:
        t = open(p, encoding='utf-8', errors='replace').read()
    except OSError:
        print('%s: NOT FOUND' % fname)
        continue
    methods = re.findall(r'(?:public|private|internal|protected)\s+(?:static\s+)?[\w<>\[\]]+\s+([\w\u4e00-\u9fff_0-9]+)\s*\(', t)
    uniq = list(dict.fromkeys(methods))
    print('\n===== %s: %d lines, %d methods =====' % (fname, t.count('\n'), len(uniq)))
    keys = ('脚本', '命令', '指令', '任务', '调度', '等待', '保存窗', '物化', '推进', '载入', '关卡', '换幕', '事件')
    picked = [m for m in uniq if any(k in m for k in keys)][:26]
    for m in picked:
        print('  ', m)

# opcode dispatch hints: case blocks or tables named 命令/指令 across the tree
print('\n===== opcode/table hints across wof_cs =====')
for p in glob.glob(SRC + r'\**\*.cs', recursive=True):
    t = open(p, encoding='utf-8', errors='replace').read()
    for kw in ('脚本命令', '指令表', '命令表', '脚本字节', 'opcode', '命令分发', '脚本解释'):
        n = t.count(kw)
        if n:
            print('  %s %-8s %d' % (p.split('\\')[-1][:30], kw, n))
