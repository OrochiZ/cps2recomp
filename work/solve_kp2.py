# -*- coding: utf-8 -*-
"""求解器 v2: 剥标点归一化 + 容忍1冲突 + 多轮传播 + 手工更正(劉)。"""
import struct, sys
from collections import defaultdict, Counter
sys.stdout.reconfigure(encoding='utf-8')

data = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
n = len(data) // 2
words = struct.unpack('>%dH' % n, data[:n * 2])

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
     0x780: '新', 0x782: '野', 0x784: '城', 0x786: '劉', 0x788: '備', 0x78A: '様',
     0x78C: '曹', 0x78E: '軍', 0x790: '何', 0x792: '安', 0x794: '心', 0x796: '作',
     0x798: '戰', 0x79A: '武', 0x79C: '行', 0x79E: '遜',
     0x8A0: '銅', 0x8A2: '錘', 0x8A4: '落', 0x8A6: '日',
     0x2CA: '。', 0x1AC: '…', 0x1A8: '！', 0x1AE: '、',
     0x202: 'い', 0x244: 'す', 0x2AE: 'ま',
     0x200: 'あ', 0x208: 'お', 0x224: 'く', 0x22A: '取', 0x22C: 'を',
     0x240: 'さ', 0x266: 'て', 0x2A0: 'は', 0x2E0: 'り', 0x2E4: 'っ',
     0x2EE: 'げ', 0x30C: 'だ', 0x328: 'び', 0x6C0: '道', 0x74C: '逃',
     0x768: '操', 0x7AA: '武', 0x7AC: '将', 0x7AE: '選', 0x7C2: '休',
     0xA28: '華', 0xA2A: '容'}

LINES = [
    '2200年まえ中国大陸に漢と呼ばれる帝国があった',
    '劉邦が築いた漢帝国も400年を過ぎついに乱れる時がやってきた',
    '混乱に乗じて政権を握った董卓は暴虐のかぎりを尽くし民を苦しめた',
    '漢王朝の血を引く劉備は関羽張飛趙雲と共に連合軍に加わり董卓の野望を打ち砕いた',
    'それから7年漢の3分の1を手に入れた曹操は自らを魏王と名乗り劉備たちの住む荊州に攻め込んできた',
    '劉備様曹軍100万が攻め込んで参りました',
    'な何ぃ',
    'ご安心くださいすでに作戦を練ってあります武将をお選びください',
    '敵将李典討ち取ったりぃ',
    '敵将李典博望坡で小休止を取っています一気に討ち取るのです',
    '敵将夏侯惇討ち取ったりぃ',
    '魏王曹操を討ち取ったぞ',
    '曹操は華容道に逃げます追い詰めて討つのです',
    '恩に着るぞまた会おう劉備兄弟',
    '関羽ご苦労であった',
    'そなたの活躍で無事荊州を取り戻すことができた',
    '女の仇は女の剣で討つ',
    '孫権殿曹軍100万を前にしてもはやこれまでです',
    '共に力を合わせて戦いましょう',
    '万事急ぐべからず火計で攻めます',
]
PUNCT = set('。、！…・ー ')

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

def norm_codes(codes):
    return [c for c in codes if M.get(c) not in PUNCT]

def try_align(codes, text):
    best = None
    tl = list(text)
    for st in range(0, max(1, len(tl) - len(codes) + 1)):
        cand, hit, bad = {}, 0, 0
        ok = True
        for j, code in enumerate(codes):
            ch = tl[st + j] if st + j < len(tl) else None
            if ch is None:
                ok = False
                break
            if code in M:
                if M[code] == ch:
                    hit += 1
                else:
                    bad += 1
            else:
                if cand.get(code, ch) != ch:
                    bad += 1
                else:
                    cand[code] = ch
        if ok and bad <= 1 and hit + len(cand) == len(codes) and hit >= 3:
            score = hit - bad * 2
            if best is None or score > best[0]:
                best = (score, cand, hit)
    return best

votes = defaultdict(Counter)
for addr, codes in segs:
    nc = norm_codes(codes)
    if len(nc) < 5:
        continue
    for line in LINES:
        r = try_align(nc, line)
        if r:
            for c, ch in r[1].items():
                votes[c][ch] += 1

solved = {}
for c, cnt in votes.items():
    ch, v = cnt.most_common(1)[0]
    if v >= 1 and (len(cnt) == 1 or cnt.most_common(2)[1][1] == 0):
        solved[c] = ch
print('本轮解出:', len(solved))
for c, ch in sorted(solved.items()):
    print('  %03X = %s' % (c, ch))
M.update(solved)

out = []
for addr, codes in segs:
    txt = ''.join(M.get(c, '〼') for c in codes)
    if any(ch != '〼' and ch != ' ' for ch in txt):
        out.append('%06X %s' % (addr, txt))
open(r'G:\EmuSrc\cps2recomp\work\wofj\dialogue_solved2.txt', 'w', encoding='utf-8').write('\n'.join(out))
print()
print('\n'.join(out[:60]))
