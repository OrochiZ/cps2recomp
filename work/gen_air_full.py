"""Generates the full .air with stand/walk/jump/jump-kick/3 punch combo actions.
All Clsn boxes computed straight from ROM (frame tails + the 0xE4F02 table)."""

import struct

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
BASE = 0xE4F02


def box(bid):
    if not bid:
        return None
    x0, xs, y0, ys = struct.unpack_from('>hhhh', mem, BASE + bid)
    return (x0, x0 + xs, y0, y0 + ys)  # game: x[left,right] y[low,high] above ground


def clsn2(rect):
    return 'Clsn2[0] = %d, -%d, %d, -%d' % (rect[0], rect[3], rect[1], rect[2])


def clsn1(rect):
    return 'Clsn1[0] = %d, -%d, %d, -%d' % (rect[0], rect[3], rect[1], rect[2])


def frame(at):
    a6, data, dur = struct.unpack_from('>IIh', mem, at)
    hurt, atk = struct.unpack_from('>HH', mem, a6 - 6)
    jump = struct.unpack_from('>I', mem, at + 10)[0] if dur < 0 else None
    return dict(a6=a6, data=data, dur=dur, hurt=hurt, atk=atk, jump=jump)


def emit_action(out, number, name, entries, yoff=None, comment=''):
    out.write('; ---------------- %s ----------------\n' % name)
    if comment:
        out.write(comment)
    out.write('[Begin Action %d]\n' % number)
    first = True
    for e in entries:
        f = frame(e[0])
        h, a = box(f['hurt']), box(f['atk'])
        if first and len(entries) > 1:
            out.write('Loopstart\n')
            first = False
        if h:
            out.write('Clsn2: 1\n %s\n' % clsn2(h))
        if a:
            out.write('Clsn1: 1\n %s\n' % clsn1(a))
        tag = e[1] if len(e) > 1 else ''
        y = yoff(e) if yoff else 0
        out.write('%d,%d, 0,%d, %d\n' % (number, e[0][1] if isinstance(e[0], tuple) else 0, y,
                                         f['dur'] & 0x7FFF if f['dur'] < 0 else f['dur']))
        out.write('; %s | desc=%06X 状态=%08X dur=%d%s H=%04X A=%04X\n'
                  % (tag, f['a6'], f['data'], f['dur'],
                     ' ->JUMP %06X' % f['jump'] if f['jump'] else '',
                     f['hurt'], f['atk']))


out = open(r'G:\EmuSrc\cps2recomp\work\wofj\mugen\guanyu_idle_preview.air', 'w', encoding='utf-8')
out.write('''; =====================================================================
; wofj 关羽 动作集(判定框+起伏+物理注释版) — 精灵为占位索引=游戏帧号
; ---------------------------------------------------------------------
; 数据源: ROM 脚本/帧块/框表@0xE4F02(8B=[x0,xspan,y0,yspan] 角点+跨度)
; 坐标换算: 游戏x=前向空间(右向不镜像) y=离地高度 → Mugen y 取负
; 动画脚本格式: [desc 4B][状态写入 4B][时长 2B]; 负时长=|dur|+跳转
; ★ 状态写入长字节观察: +31字节 05=普通 04=攻击激活帧 11=跳跃事件帧
;   00000001=拳3标记帧; +32/33字 = AniStatCD(状态机事件字)
; =====================================================================

''')

# ---- 0 站立 ----
out.write('''; ---- 站立: 钉帧(待机每帧重装, 无循环) | Hurt=00A0 x[-21,16] y[16,63] ----
[Begin Action 0]
Clsn2: 1
 Clsn2[0] = -21, -63, 16, -16
0,0, 0,0, -1
; 帧0 desc=071542 状态=0500FFFF dur=1(钉住不流逝) B=03C8

''')

# ---- 20 行走 ----
out.write('''; ---- 行走循环: 8帧×4t, 起伏=帧元素y(±1px三角波,周期4, 全tile同步平移) ----
; 原始y序列 81,82,83,82,81,82,83; 腿tile步进 0300→0348; 帧6=跨步帧(7记录)
[Begin Action 20]
''')
bob_y = [0, 0, -1, -2, -1, 0, -1, -2]       # Mugen y per frame 1-8
game_y = [81, 81, 82, 83, 82, 81, 82, 83]   # 游戏基准 y per frame 1-8
for i, at in enumerate([0x70808 + k * 10 for k in range(8)]):
    f = i + 1
    h, a = box(frame(at)['hurt']), box(frame(at)['atk'])
    if i == 0:
        out.write('Loopstart\n')
    out.write('Clsn2: 1\n %s\nClsn1: 1\n %s\n' % (clsn2(h), clsn1(a)))
    out.write('20,%d, 0,%d, 4\n; 帧%d | 游戏y=%d | H=0008 A=02E8(存疑:推挤或休眠)\n'
              % (f, bob_y[i], f, game_y[i]))

# ---- 40 跳跃 ----
out.write('''
; ---- 跳跃(浮空 C=0C): 时间驱动动画(非物理联动!) 4帧: 蹲2t/升12t/降12t/滞空∞ ----
; ★ 坐标因果: 动画按时长走, 位置按物理走, 两套独立:
;   起跳瞬间(状态=11000001帧触发D=0→2): VelZ=0x05D1(16.16≈5.82px/f)
;   AccelZ=-0x43(≈0.26px/f²) VelX=0/±2(按输入); 空中A键→跳跃踢(AtkType 0x30/0x40)
;   落地: 有输入→站立输入, 无输入→AniStatCD<0→回站立
''')
entries = [(0x70984, '蹲(起跳预备)'), (0x7098E, '上升'), (0x70998, '下降'), (0x709A2, '滞空保持')]
out.write('[Begin Action 40]\n')
for i, (at, tag) in enumerate(entries):
    fr = frame(at)
    h, a = box(fr['hurt']), box(fr['atk'])
    if h:
        out.write('Clsn2: 1\n %s\n' % clsn2(h))
    dur = -1 if fr['dur'] < 0 else fr['dur']
    out.write('40,%d, 0,0, %d\n; %s | desc=%06X 状态=%08X dur=%d%s\n'
              % (i, dur, tag, fr['a6'], fr['data'], fr['dur'],
                 ' ->JUMP 自身(滞空钉帧, dur字=0x7FFF)' if fr['jump'] else ''))

# ---- 45 跳跃踢 ----
out.write('''
; ---- 跳跃踢(空中A键, D=6, 脚本@0709BE): 蓄8t → 踢姿∞(攻击框激活) ----
''')
out.write('[Begin Action 45]\n')
for i, (at, tag) in enumerate([(0x709BE, '踢蓄力'), (0x709C8, '踢姿(保持)')]):
    fr = frame(at)
    h, a = box(fr['hurt']), box(fr['atk'])
    if h:
        out.write('Clsn2: 1\n %s\n' % clsn2(h))
    if a:
        out.write('Clsn1: 1\n %s\n' % clsn1(a))
    out.write('45,%d, 0,0, %d\n; %s | 状态=%08X%s\n'
              % (i, -1 if fr['dur'] < 0 else fr['dur'], tag, fr['data'],
                 ' ->JUMP 自身(保持到落地)' if fr['jump'] else ''))

# ---- 200/201/202 三段拳 ----
combos = [(0, 0x70A30, '拳1(ComboLev0)'), (1, 0x70A52, '拳2(ComboLev1)'), (2, 0x70A74, '拳3·终段(ComboLev2)')]
for lev, start_at, name in combos:
    off = struct.unpack_from('>h', mem, 0x70A2A + lev * 2)[0]
    at = 0x70A2A + off
    entries = []
    n = 0
    while n < 8:
        entries.append((at, 'f%d' % n))
        fr = frame(at)
        if fr['dur'] < 0:
            break
        at += 10
        n += 1
    out.write('''
; ---- %s | 偏移表@070A2A[%d]=%+d → %06X | 出拳中每帧 PosX-=0x20(前移) ----
; 因果: AniStatCD<0(段尾)时: 连击中按A→下一段(出拳开始_1B412, AtkType=lev*0x10);
;   拳2段+方向输入+敌人状态满足→抓投分支(伤害0x0E/0x20/0x40); 段尾 JUMP 0707FE=接回站立流
''' % (name, lev, off, at))
    out.write('[Begin Action %d]\n' % (200 + lev))
    for i, (atx, tag) in enumerate(entries):
        fr = frame(atx)
        h, a = box(fr['hurt']), box(fr['atk'])
        active = ' ★攻击帧(状态=00040000)' if (fr['data'] >> 16) & 0xFF00 == 0x0400 or fr['data'] == 0x00040000 else ''
        if h:
            out.write('Clsn2: 1\n %s\n' % clsn2(h))
        if a:
            out.write('Clsn1: 1\n %s\n' % clsn1(a))
        out.write('%d,%d, 0,0, %d\n; %s | desc=%06X 状态=%08X dur=%d%s\n'
                  % (200 + lev, i, fr['dur'] & 0x7FFF if fr['dur'] < 0 else fr['dur'],
                     tag, fr['a6'], fr['data'], fr['dur'],
                     ' ->JUMP %06X' % fr['jump'] if fr['jump'] else '') + (active + '\n' if active else ''))

out.close()
print('air written')
