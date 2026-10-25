# -*- coding: utf-8 -*-
"""合并全部 OCR (含本轮 0022/0023/0024) -> 完整码表; 重新解码故事句。
行数据格式: {行号: 8个字}"""
import struct, sys
from collections import Counter
sys.stdout.reconfigure(encoding='utf-8')

OCR = {
    # 0016 结尾文本区
    0x08: '五虎大將軍黃忠?', 0x09: '長山趙子龍??', 0x0A: '關興張苞????',
    0x0B: '魏延???????', 0x0C: '馬超???????', 0x0D: '劉備關羽張飛??',
    0x0E: '大意失荊州???', 0x0F: '白帝城?????',
    # 0017
    0x15: '正宗文字漢?木棍', 0x16: '12345678', 0x17: '9????%P?',
    0x1B: '????????', 0x1C: '????????',
    # 0018
    0x88: '?????CON', 0x89: 'TINUE???', 0x8A: '銅錘落日????',
    # 0019/0023 D400-D4D0
    0x40: '??天?剛???', 0x41: '關???????',
    # 0020/0021
    0x68: '蝦????王??', 0x6A: '風調羽張蘆追徐昇', 0x6C: '?{}'.format('?'),
    0x78: '新野城迎備械曹軍', 0x79: '何安心作戰武行遜', 0x7A: '妹喬李事曲由??',
    # 0022 D200-D3F0 (本轮 OCR, 噪声大, 仅收录可信行)
    0x20: '立春門闖島???', 0x22: '那?決死戰的者誰',
    # 0025
    0x58: '呂布???????',
}

M = {}
for r, s in OCR.items():
    for i, ch in enumerate(s[:8]):
        if ch and ch != '?':
            M[(r << 4) | (i << 1)] = ch
M[0x020] = ' '

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
n = len(data) // 2
words = struct.unpack('>%dH' % n, data[:n * 2])

def dec(w):
    g = w & 0xFFF
    return M.get(g, '〼')

# 解码贴图脚本的句子行 (attr=0002 = 剧情页) + 游程
import re
src = open(r'G:\EmuSrc\cps2recomp\work\wofj\tile_scripts.txt', encoding='utf-8').read()
lines = []
for blk in src.split('=== ')[1:]:
    head, *cmds = blk.splitlines()
    for c in cmds:
        m = re.match(r'\s*r=([0-9A-F]{2}) c=([+-]\d+) attr=([0-9A-F]{4}) n=(\d+) \| (.*)', c)
        if not m:
            continue
        txt = ''.join(dec(int(t, 16) & 0xFFF) for t in m.group(5).split())
        lines.append('[%s] %s' % (m.group(3), txt))
out = '\n'.join(lines)
open(r'G:\EmuSrc\cps2recomp\work\wofj\story_decoded.txt', 'w', encoding='utf-8').write(out)
print('known map:', len(M))
print(out[:2200])
