# -*- coding: utf-8 -*-
"""汇总码表 OCR -> code->char 映射; 解码 program.bin 全部文本串。
映射规则: 文本词 W -> glyph 码 g = W & 0xFFF (12位); 字表每行8字:
  行 r (=g>>4), 列 i (=(g&0xF)>>1); 行标签 D<r*0x10>.
锚点验证: D080,D082,...,D08A = 五虎大將軍 (字符串中应为连续词)."""
import struct
from collections import Counter

# ---- OCR 结果 (行标签 -> 8 个字, X=空/乱, ?=不确定) ----
# 0016 (D080-D14F..): OCR 给的行
OCR = {
    0x08: '五 虎 大 將 軍 黃 忠 X',
    0x09: '長 山 趙 子 龍 X X',
    0x0A: '關 興 張 苞 X X X X',
    0x0B: '魏 延 X X X X X X',
    0x0C: '馬 超 X X X X X X',
    0x0D: '劉 備 關 羽 張 飛 X X',
    0x0E: '大 意 失 荊 州 X X X',
    0x0F: '白 帝 城 X X X X X',
    0x15: '正 宗 文 字 漢 助? 木 棍',
    0x16: '1 2 3 4 5 6 7 8',
    0x17: '9 % P X X X X X',
    0x1A: '護 神 本 宮 志 集 英 社',
    0x1B: 'あ い う え お X X X',
    0x1C: 'か き く け こ わ ん X',
    0x1D: 'X X X X X X X X',
    0x88: 'X X X X X C O N',   # 0018: D880 行 C O N T I N U E 从第6格起
    0x89: 'U E X X X X X X',
    0x8A: '銅 錘 落 日 X X X X',
    0x4A: '↑ ↓ X X X X 天 伶 X',
    0x4B: '☞ 奈 黄 刀 恒 月 怒 红',
    0x4C: '→ 桜 匕 首 撻 弉 X X',
    0x68: '蝦 い? X 却 剩 王 力 X',
    0x6A: '風 調 羽 張 蘆 追 徐 昇',
    0x6C: '崔 X X X X X X X',
    0x78: '新 野 城 迎 備 械 曹 軍',
    0x79: '何 安 心 作 戰 武 行 遜',
    0x7A: '妹 喬 李 事 曲 由 X X',
}

def build_map():
    m = {}
    for r, s in OCR.items():
        for i, ch in enumerate(s.split()):
            g = (r << 4) | (i << 1)
            if ch not in ('X',):
                m.setdefault(g, ch)
    return m

M = build_map()
print('map size:', len(M))

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
n = len(data) // 2
words = struct.unpack('>%dH' % n, data[:n * 2])

# 锚点: 五虎大將軍 = D080 D082 D084 D086 D088 D08A
pat = [0xD080 + 2 * i for i in range(6)]
hits = [i for i in range(n - 6) if list(words[i:i + 6]) == pat]
print('anchor 五虎大將軍 hits:', [hex(h * 2) for h in hits])

def decode(w):
    if w == 0xD020:
        return ' '
    g = w & 0xFFF
    if g & 1:
        return '?'      # 奇数码不应出现在文本里
    return M.get(g, '\u3000')  # 未识别->全角空格占位

def is_txt(w):
    return 0xD000 <= w <= 0xD9FF

# 全部 run 解码 (len>=4), 输出前 120 段
runs, s = [], None
for i in range(n):
    if is_txt(words[i]):
        if s is None:
            s = i
    else:
        if s is not None and i - s >= 4:
            runs.append((s, i))
        s = None
out = []
for a, b in runs:
    txt = ''.join(decode(w) for w in words[a:b])
    out.append((a * 2, txt))
with open(r'G:\EmuSrc\cps2recomp\work\wofj\text_decoded.txt', 'w', encoding='utf-8') as f:
    for addr, t in out:
        f.write('%06X %s\n' % (addr, t))
print('runs:', len(out))
for addr, t in out[:60]:
    print('%06X %s' % (addr, t))
