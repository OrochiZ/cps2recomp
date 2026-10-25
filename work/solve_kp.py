# -*- coding: utf-8 -*-
"""已知明文对齐求解器: 用文档台词撞 ROM 码表游程, 解故事字块。
产出: 新增 code->char 映射 + 全部游程解码。"""
import struct, sys, re
from collections import Counter, defaultdict
sys.stdout.reconfigure(encoding='utf-8')

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
n = len(data) // 2
words = struct.unpack('>%dH' % n, data[:n * 2])

# ---- 已有映射 (OCR, 含校正: 様) ----
M = {0x020: ' ', 0x080: '五', 0x082: '虎', 0x084: '大', 0x086: '將', 0x088: '軍',
     0x08A: '黃', 0x08C: '忠', 0x090: '長', 0x092: '山', 0x094: '趙', 0x096: '子',
     0x098: '龍', 0x0A0: '關', 0x0A2: '興', 0x0A4: '張', 0x0A6: '苞', 0x0B0: '魏',
     0x0B2: '延', 0x0C0: '馬', 0x0C2: '超', 0x0D0: '劉', 0x0D2: '備', 0x0D4: '關',
     0x0D6: '羽', 0x0D8: '張', 0x0DA: '飛', 0x0E0: '大', 0x0E2: '意', 0x0E4: '失',
     0x0E6: '荊', 0x0E8: '州', 0x0F0: '白', 0x0F2: '帝', 0x0F4: '城',
     0x150: '正', 0x152: '宗', 0x154: '文', 0x156: '字', 0x158: '漢', 0x15C: '木',
     0x15E: '棍', 0x160: '1', 0x162: '2', 0x164: '3', 0x166: '4', 0x168: '5',
     0x16A: '6', 0x16C: '7', 0x16E: '8', 0x170: '9',
     0x580: '呂', 0x582: '布', 0x680: '蝦', 0x6A0: '風', 0x6A2: '調', 0x6A4: '羽',
     0x6A6: '張', 0x6A8: '蘆', 0x6AA: '追', 0x6AC: '徐', 0x6AE: '昇',
     0x780: '新', 0x782: '野', 0x784: '城', 0x786: '迎', 0x788: '備', 0x78A: '様',
     0x78C: '曹', 0x78E: '軍', 0x790: '何', 0x792: '安', 0x794: '心', 0x796: '作',
     0x798: '戰', 0x79A: '武', 0x79C: '行', 0x79E: '遜',
     0x8A0: '銅', 0x8A2: '錘', 0x8A4: '落', 0x8A6: '日'}
# 疑似标点 (句读, 高频)
PUNCT_GUESS = {0x2CA: '。', 0x1AC: '…', 0x1A8: '！', 0x1AE: '、'}
M.update(PUNCT_GUESS)

# ---- 已知明文 (retry-games 前編/後編 台词) ----
LINES = [
    '2200年まえ、中国大陸に漢と呼ばれる帝国があった。',
    '劉邦が築いた漢帝国も400年を過ぎ、ついに乱れる時がやってきた。',
    '混乱に乗じて政権を握った董卓は、暴虐のかぎりを尽くし、民を苦しめた。',
    '漢王朝の血を引く劉備は関羽、張飛、趙雲と共に連合軍に加わり、董卓の野望を打ち砕いた。',
    'それから7年、漢の3分の1を手に入れた曹操は自らを魏王と名乗り、劉備たちの住む荊州に攻め込んできた。',
    '劉備様、曹軍100万が攻め込んで参りました。',
    'な何ぃ。',
    'ご安心ください。すでに作戦を練ってあります。武将をお選びください。',
    '敵将李典、討ち取ったりぃー',
    '敵将李典、博望坡で小休止を取っています。一気に討ち取るのです。',
    '敵将夏侯惇、討ち取ったりぃー',
    '魏王曹操を討ち取ったぞ！',
    '曹操は華容道に逃げます。追い詰めて討つの・です。',
    '恩に着るぞ！また会おう劉備兄弟！',
    '関羽、ご苦労であった。',
    'そなたの活躍で、無事、荊州を取り戻すことができた。',
    '女の仇は女の剣で討つ！',
    '孫権殿、曹軍100万を前に、もはやこれまでです。',
    '共に力を合わせて戦いましょう。',
    '万事急ぐべからず。火計で攻めます。',
]

# ---- 语料: 全部 D 族词游程 + 贴图脚本文本命令 ----
segs = []
s = None
for i in range(n):
    w = words[i]
    if 0xD000 <= w <= 0xDFFF and (w & 1) == 0:
        if s is None:
            s = i
    else:
        if s is not None and i - s >= 5:
            segs.append((s * 2, [words[k] & 0xFFF for k in range(s, i)]))
        s = None
print('语料段:', len(segs))

def try_align(codes, text):
    """尝试把 codes 对齐到 text 的某个子串; 返回新映射候选 dict 或 None"""
    tl = list(text)
    best = None
    for st in range(0, max(1, len(tl) - len(codes) + 1)):
        cand, known_hit, conflict = {}, 0, 0
        for j, code in enumerate(codes):
            ch = tl[st + j] if st + j < len(tl) else None
            if ch is None:
                conflict += 1
                break
            if code in M:
                if M[code] != ch:
                    conflict += 1
                else:
                    known_hit += 1
            else:
                if cand.get(code, ch) != ch:
                    conflict += 1
                else:
                    cand[code] = ch
        if conflict == 0 and (known_hit + len(cand)) == len(codes) and known_hit >= 2:
            if best is None or known_hit > best[0]:
                best = (known_hit, cand)
    return best

new = defaultdict(list)
for addr, codes in segs:
    for line in LINES:
        r = try_align(codes, line)
        if r:
            for c, ch in r[1].items():
                new[(c, ch)].append(addr)

# 一致性投票
solved = {}
conf = []
for (c, ch), addrs in sorted(new.items(), key=lambda kv: -len(kv[1])):
    pass
votes = defaultdict(Counter)
for (c, ch), addrs in new.items():
    votes[c][ch] += len(addrs)
for c, cnt in votes.items():
    ch, v = cnt.most_common(1)[0]
    if v >= 2 and len(cnt) == 1:
        solved[c] = ch
    elif v >= 2:
        solved[c] = ch
        conf.append((c, dict(cnt)))

print('解出新映射:', len(solved), '冲突:', conf[:8])
for c, ch in sorted(solved.items()):
    print('  %03X = %s' % (c, ch))
M.update(solved)

# ---- 用全映射解码输出 ----
out = []
for addr, codes in segs:
    txt = ''.join(M.get(c, '〼') for c in codes)
    if any(ch != '〼' for ch in txt):
        out.append('%06X %s' % (addr, txt))
open(r'G:\EmuSrc\cps2recomp\work\wofj\dialogue_solved.txt', 'w', encoding='utf-8').write('\n'.join(out))
print()
print('解码样例:')
for l in out[:45]:
    print(' ', l)
