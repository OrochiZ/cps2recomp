# -*- coding: utf-8 -*-
"""最终合并: OCR 行 -> code->char 映射; 解码全部 D 族文本; 字符串地址 xref。
行 r 的第 i 个字 = 码 (r<<4)|(i<<1)。"""
import struct
from collections import Counter, defaultdict

# ---- 全部 OCR 行数据 (手工汇总自 10 张截图的视觉识别) ----
OCR = {
    # 0016 (结尾文本区)
    0x08: '五 虎 大 將 軍 黃 忠 ?', 0x09: '長 山 趙 子 龍 X X',
    0x0A: '關 興 張 苞 X X X X', 0x0B: '魏 延 X X X X X X',
    0x0C: '馬 超 X X X X X X', 0x0D: '劉 備 關 羽 張 飛 X X',
    0x0E: '大 意 失 荊 州 X X X', 0x0F: '白 帝 城 X X X X X',
    # 0017
    0x15: '正 宗 文 字 漢 ? 木 棍 X', 0x16: '1 2 3 4 5 6 7 8',
    0x17: '9 % P X X X X X', 0x1A: '護 神 本 宮 志 集 英 社',
    0x1B: 'あ い う え お X X X', 0x1C: 'か き く け こ わ ん X',
    # 0018
    0x88: 'X X X X X C O N', 0x89: 'U E X X X X X X',
    0x8A: '銅 錘 落 日 X X X X',
    # 0019
    0x4A: '? ? X X X X 天 伶 X', 0x4B: '? 奈 黄 刀 恒 月 怒 红',
    0x4C: '? ? 匕 首 撻 弉 X X',
    # 0020
    0x68: '蝦 ? X 却 剩 王 力 X', 0x6A: '風 調 羽 張 蘆 追 徐 昇',
    0x6C: '崔 X X X X X X X',
    # 0021
    0x78: '新 野 城 迎 備 械 曹 軍', 0x79: '何 安 心 作 戰 武 行 遜',
    0x7A: '妹 喬 李 事 曲 由 X X',
    # 0022 (D200- 主块)
    0x20: '立 春 門 闖 島 X X X', 0x21: 'X X X X X X X X',
    # 0025
    0x58: '呂 布 呂 布 X X X X',
}

M = {}
dup = []
for r, s in OCR.items():
    for i, ch in enumerate(s.split()):
        g = (r << 4) | (i << 1)
        if ch in ('X', '?'):
            continue
        if g in M and M[g] != ch:
            dup.append((g, M[g], ch))
        M[g] = ch
print('map:', len(M), 'dups:', dup)

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
n = len(data) // 2
words = struct.unpack('>%dH' % n, data[:n * 2])

def decode(w):
    g = w & 0xFFF
    if g == 0x020:
        return ' '
    return M.get(g, chr(0x3021 + (g & 0xFF)) if False else '〼')

def is_txt(w):
    return 0xD000 <= w <= 0xD9FF and (w & 1) == 0

runs, s = [], None
for i in range(n):
    if is_txt(words[i]):
        if s is None:
            s = i
    else:
        if s is not None and i - s >= 4:
            runs.append((s, i))
        s = None

known_frac = []
lines = []
for a, b in runs:
    seg = [words[i] & 0xFFF for i in range(a, b)]
    k = sum(1 for g in seg if g in M or g == 0x20)
    known_frac.append(k / len(seg))
    lines.append('%06X [%2d/%2d] %s' % (a * 2, k, len(seg), ''.join(decode(g) for g in
            [words[i] & 0xFFF for i in range(a, b)])))
open(r'G:\EmuSrc\cps2recomp\work\wofj\text_decoded.txt', 'w', encoding='utf-8').write('\n'.join(lines))
print('runs:', len(runs), 'avg known frac: %.2f' % (sum(known_frac) / len(known_frac)))

# 未识别高频码 (需要更多 OCR 覆盖)
freq = Counter(words[i] & 0xFFF for a, b in runs for i in range(a, b) if (words[i] & 0xFFF) not in M and (words[i] & 0xFFF) != 0x20)
print('top unknown codes:', ['%03X:%d' % (w, c) for w, c in freq.most_common(24)])
for L in lines[:40]:
    print(L)
