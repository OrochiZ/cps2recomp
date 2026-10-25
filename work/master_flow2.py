"""Finds StageScriptTable/StageSelectorStateTable constants, reads them from ROM,
and dumps the cold-start coroutine chain (the boot master sequence)."""

import glob
import re
import struct

SRC = r'G:\wof\wt1\wof_cs\src'
t = open(SRC + r'\Cps1LevelScript.cs', encoding='utf-8', errors='replace').read()
for kw in ('StageScriptTable', 'StageSelectorStateTable', 'StageControllerBase'):
    m = re.search(r'[^\n]*' + kw + r'[^\n]*=[^\n]*\n', t)
    if m:
        print(m.group(0).strip()[:140])

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
m = re.search(r'StageScriptTable\s*=\s*(0[xX][0-9A-Fa-f]+)', t)
if m:
    base = int(m.group(1), 16)
    print('\n关卡脚本指针表 @%06X:' % base)
    for i in range(14):
        ptr = struct.unpack_from('>I', mem, base + i * 4)[0]
        head = mem[ptr:ptr + 8] if 0x400 <= ptr < 0x100000 else b''
        print('  场景 %2d -> %06X  头字节: %s' % (i, ptr, ' '.join('%02X' % b for b in head)))

m2 = re.search(r'StageSelectorStateTable\s*=\s*(0[xX][0-9A-Fa-f]+)', t)
if m2:
    b2 = int(m2.group(1), 16)
    print('\n场景→控制器状态表 @%06X: %s' % (b2, ' '.join('%02X' % x for x in mem[b2:b2 + 14])))

chain = ''
for p in glob.glob(SRC + r'\Cps1ColdStartCoroutineChain*.cs', recursive=True):
    chain = open(p, encoding='utf-8', errors='replace').read()
    print('\n=== %s (%d chars) — 方法名与顺序线索 ===' % (p.split('\\')[-1], len(chain)))
    for mm in re.finditer(r'//\s*([^\n]{10,110})', chain):
        s = mm.group(1).strip()
        if any(k in s for k in ('任务', '槽', '冷启动', '标题', '链', '0700', '调度')):
            print('  ' + s[:110])
