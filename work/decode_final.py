# -*- coding: utf-8 -*-
"""最终码表解码: 合并全部 OCR 行 -> code:char; 解码 tile_scripts + 原始 runs。
输出: hanzi_codetable.txt (码表) + text_full.txt (带版式全文)"""
import struct, re
from collections import Counter

# ============ OCR 行汇总 (行 -> 8字) ============
# 来源: 0016(D080-0F), 0017(D150-D1D0), 0018(D880+), 0019/0023(D400-D4D0),
#       0020(D680+), 0021(D780+), 0022(D200-D3F0), 0025(D580+)
OCR = {
    0x08: '五 虎 大 將 軍 黃 忠 ?', 0x09: '長 山 趙 子 龍 ? ?',
    0x0A: '關 興 張 苞 ? ? ? ?', 0x0B: '魏 延 ? ? ? ? ? ?',
    0x0C: '馬 超 ? ? ? ? ? ?', 0x0D: '劉 備 關 羽 張 飛 ? ?',
    0x0E: '大 意 失 荊 州 ? ? ?', 0x0F: '白 帝 城 ? ? ? ? ?',
    0x15: '正 宗 文 字 漢 ? 木 棍 ?', 0x16: '1 2 3 4 5 6 7 8',
    0x17: '9 ? ? ? ? ? % P',
    0x1A: '護 ? 本 ? ? 集 ? ?', 0x1B: '? ? ? ? ? ? ? ?',
    0x1C: '? ? ? ? ? ? ? ?',
    0x88: '? ? ? ? ? C O N', 0x89: 'T I N U E ?',
    0x8A: '銅 錘 落 日 ? ? ? ?',
    0x58: '呂 布 ? ? ? ? ? ?',
    # 0019/0023 D400-D4D0
    0x40: '? ? 天 ? 剛 ? ? ?', 0x41: '關 ? ? ? ? ? ? ?',
    0x42: '? ? ? ? ? ? ? ?', 0x43: '? ? ? ? ? ? ? ?',
    0x44: '? ? ? ? ? ? ? ?', 0x45: '? ? ? ? ? ? ? ?',
    0x46: '? ? ? ? ? ? ? ?', 0x47: '? ? ? ? ? ? ? ?',
    0x4A: '? ? ? ? ? ? 天 ?', 0x4B: '? ? 黃 ? ? 月 ? ?',
    0x4C: '? ? 匕 首 ? ? ? ?',
    # 0020 D680+
    0x68: '蝦 ? ? ? ? 王 ? ?', 0x6A: '風 ? ? 張 ? ? 徐 ?',
    0x6C: '? ? ? ? ? ? ? ?',
    # 0021 D780+
    0x78: '新 野 城 ? ? ? 曹 軍', 0x79: '? ? ? ? ? ? ? ?',
    0x7A: '? ? ? ? ? ? ? ?',
    # 0022 D200-D3F0 (主块)
    0x20: '立 春 門 闖 島 ? ? ?', 0x22: '那 ? 決 死 戰 的 者 誰',
}

M = {}
for r, s in OCR.items():
    for i, ch in enumerate(s.split()):
        if ch not in ('?', 'X'):
            M[(r << 4) | (i << 1)] = ch

# 特殊码
M[0x020] = ' '
SPECIAL = {0xD1B0: '◇', 0xD46E: '◆'}   # 0x0C36 特例(非标准2x2)

def dec(w):
    if w in SPECIAL:
        return SPECIAL[w]
    if w == 0xD020:
        return ' '
    if w & 0x8000 == 0:
        return '[8x8:%04X]' % w      # 正码=单8x8 (HUD)
    g = w & 0xFFF
    return M.get(g, '{%03X}' % g)

# ---- 解码 tile_scripts.txt ----
src = open(r'G:\EmuSrc\cps2recomp\work\wofj\tile_scripts.txt', encoding='utf-8').read()
out = []
for blk in src.split('=== ')[1:]:
    head, *cmds = blk.splitlines()
    out.append('=== ' + head)
    for c in cmds:
        m = re.match(r'\s*r=([0-9A-F]{2}) c=([+-]\d+) attr=([0-9A-F]{4}) n=(\d+) \| (.*)', c)
        if not m:
            continue
        r_, c_, a_, n_, tiles = m.groups()
        txt = ''.join(dec(int(t, 16)) for t in tiles.split())
        out.append('  r=%s c=%s attr=%s | %s' % (r_, c_, a_, txt))

# ---- 原始 runs (对白/其他) ----
data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
n2 = len(data) // 2
words = struct.unpack('>%dH' % n2, data[:n2 * 2])
runs, s = [], None
for i in range(n2):
    w = words[i]
    if 0xD000 <= w <= 0xDFFF:
        if s is None:
            s = i
    else:
        if s is not None and i - s >= 4:
            runs.append((s, i))
        s = None
out.append('')
out.append('======== 原始文本游程 (含脚本外部分) ========')
for a, b in runs:
    txt = ''.join(dec(words[i]) for i in range(a, b))
    if '{' in txt:
        out.append('%06X %s' % (a * 2, txt))

open(r'G:\EmuSrc\cps2recomp\work\wofj\text_full.txt', 'w', encoding='utf-8').write('\n'.join(out))
# 码表输出
with open(r'G:\EmuSrc\cps2recomp\work\wofj\hanzi_codetable.txt', 'w', encoding='utf-8') as f:
    for r in range(0, 0xB0):
        cells = []
        for i in range(8):
            g = (r << 4) | (i << 1)
            cells.append('%03X=%s' % (g, M.get(g, '·')))
        if any(c.split('=')[1] != '·' for c in cells):
            f.write('D%02X0: %s\n' % (r, '  '.join(cells)))
print('done. known codes:', len(M))
print('\n'.join(out[:80]))
