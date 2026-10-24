"""Generates the full .air v2: name-comment convention, fixed comment syntax,
split actions (one per game script) + concatenated complete previews + the special."""

import struct

mem = open(r'G:\EmuSrc\cps2recomp\work\wofj\program.bin', 'rb').read()
BASE = 0xE4F02


def box(bid):
    if not bid:
        return None
    x0, xs, y0, ys = struct.unpack_from('>hhhh', mem, BASE + bid)
    return (x0, x0 + xs, y0, y0 + ys)


def c2(r):
    return 'Clsn2[0] = %d, -%d, %d, -%d' % (r[0], r[3], r[1], r[2])


def c1(r):
    return 'Clsn1[0] = %d, -%d, %d, -%d' % (r[0], r[3], r[1], r[2])


def frames_of(at, limit=40):
    fs = []
    n = 0
    while n < limit:
        a6, data, dur = struct.unpack_from('>IIh', mem, at)
        hurt, atk = struct.unpack_from('>HH', mem, a6 - 6)
        jump = struct.unpack_from('>I', mem, at + 10)[0] if dur < 0 else None
        fs.append(dict(at=at, a6=a6, data=data, dur=dur, hurt=hurt, atk=atk, jump=jump))
        if dur < 0:
            break
        at += 10
        n += 1
    return fs


def action(out, number, name, details, fs, frame_notes=None, loopstart=True):
    for d in details:
        out.write('; %s\n' % d)
    out.write(';\n; %s\n[Begin Action %d]\n' % (name, number))
    for i, f in enumerate(fs):
        h, a = box(f['hurt']), box(f['atk'])
        if i == 0 and loopstart and len(fs) > 1:
            out.write('Loopstart\n')
        if h:
            out.write('Clsn2: 1\n %s\n' % c2(h))
        if a:
            out.write('Clsn1: 1\n %s\n' % c1(a))
        dur = -1 if (f['dur'] < 0 and f['jump'] == f['at']) else (f['dur'] & 0x7FFF)
        note = frame_notes(f, i) if frame_notes else ''
        out.write('%d,%d, 0,0, %d\n; @%06X desc=%06X 状态=%08X dur=%d%s | H=%04X A=%04X%s\n'
                  % (number, i, dur, f['at'], f['a6'], f['data'], f['dur'],
                     ' ->JUMP %06X' % f['jump'] if f['jump'] else '',
                     f['hurt'], f['atk'], (' ' + note) if note else ''))
    out.write('\n')


out = open(r'G:\EmuSrc\cps2recomp\work\wofj\mugen\guanyu_idle_preview.air', 'w', encoding='utf-8')
out.write('''; =====================================================================
; wofj 关羽 动作集 v2 — 判定框+起伏+物理注释; 精灵索引=游戏帧号(占位)
; 数据源: ROM 脚本(0707FE 起) / 框表@0xE4F02([x0,xspan,y0,yspan] 角点+跨度)
; 坐标: 游戏x=前向空间 y=离地高度 → Mugen y 取负
; 脚本格式: [desc 4B][状态写入 4B][时长 2B]; 负时长=|dur|+跳转(循环点)
; 状态写入+31字节: 05=普通 04=攻击激活 11=跳跃事件 01=特殊标记
;
; ◆ 拆分粒度: 一个游戏脚本(一次 SUB_247C 装载) = 一个 Action
;   (游戏按脚本切流, Mugen 按 Action 切换, 一一对应)
;   相位(D 层)在帧注释里标出, 不拆 — 拆开就丢了钉帧/自跳语义
; ◆ 完整版: 跨脚本的连招另给拼接预览 Action(仅供 FF 预览连招,
;   判定与语义以拆分版为准)
; =====================================================================

''')

# --- 0 站立 (只含钉帧; 帧1-8 属于行走 Action 20) ---
out.write('; 钉帧机制: 待机每帧重装帧0, 永不循环(数据证实 wof 无待机呼吸)\n')
out.write('; Hurt=00A0 x[-21,16] y[16,63]\n;\n; 站立\n[Begin Action 0]\n')
f0 = frames_of(0x707FE)[0]
h0 = box(f0['hurt'])
out.write('Clsn2: 1\n %s\n0,0, 0,0, -1\n; @%06X desc=%06X 状态=%08X dur=1(钉住不流逝) B=03C8\n\n'
          % (c2(h0), f0['at'], f0['a6'], f0['data']))

# --- 20 行走 ---
bob = [0, 0, -1, -2, -1, 0, -1, -2]
gy = [81, 81, 82, 83, 82, 81, 82, 83]
out.write('; 8帧×4t; 起伏=帧元素y ±1px三角波(周期4, 全tile同步平移 — 原始y 81..83)\n')
out.write('; 腿tile步进0300→0348; 帧6=跨步帧(7记录); A=02E8 语义存疑(推挤/休眠)\n;\n; 行走循环\n[Begin Action 20]\n')
for i, f in enumerate(frames_of(0x70808)):
    h, a = box(f['hurt']), box(f['atk'])
    if i == 0:
        out.write('Loopstart\n')
    out.write('Clsn2: 1\n %s\nClsn1: 1\n %s\n' % (c2(h), c1(a)))
    out.write('20,%d, 0,%d, 4\n; 帧%d 游戏y=%d\n' % (i + 1, bob[i], i + 1, gy[i]))
out.write('\n')

# --- 40 跳跃 ---
action(out, 40, '跳跃',
       ['时间驱动动画, 位置按物理走 — 两套独立:',
        '起跳(状态=11000001帧): VelZ=0x05D1(≈5.82px/f) AccelZ=-0x43(≈0.26px/f²) VelX=0/±2',
        '相位: 蹲2t→升12t→降12t→滞空∞(dur=0x7FFF自跳钉帧); 落地由状态机切流',
        '空中A键→跳跃踢(AtkType 0x30静止/0x40移动)'],
       frames_of(0x70984), loopstart=False,
       frame_notes=lambda f, i: ['蹲', '上升★事件帧', '下降', '滞空钉帧'][i])

# --- 45 跳跃踢 ---
action(out, 45, '跳跃踢',
       ['空中A键触发(D=6); 蓄8t→踢姿∞; Clsn1 仅在保持帧激活'],
       frames_of(0x709BE), loopstart=False,
       frame_notes=lambda f, i: ['蓄力', '踢姿(保持, Clsn1激活)'][i])

# --- 200-202 三段拳 ---
punch_details = [
    '出拳中每帧 PosX-=0x20(前移); AniStatCD<0(段尾)时: 按A→下一段(AtkType=lev*0x10)',
    '拳2段+方向+敌人状态满足→抓投分支(伤害0x0E/0x20/0x40); 段尾 JUMP 0707FE=接回站立流',
]
for lev, name in enumerate(['拳1', '拳2', '拳3·终段']):
    off = struct.unpack_from('>h', mem, 0x70A2A + lev * 2)[0]
    action(out, 200 + lev, name,
           ['偏移表@070A2A[%d]=%+d' % (lev, off)] + punch_details,
           frames_of(0x70A2A + off), loopstart=False,
           frame_notes=lambda f, i: '★攻击帧' if f['data'] == 0x00040000 else '')

# --- 205/206 下上拳 ---
action(out, 205, '下上拳(升龙式必杀)',
       ['触发: 站立中按A且RKey1<0(下上蓄); 霸体OBJ+0x78=3; AtkAnimId=8; AtkType=0x60',
        'D0起跳: VelX=±3(前冲) VelX2=±2 VelZ=0x0500; 每命中一次 AtkType+0x10(≤0x80 多段)',
        'D2上升→AniStatCD事件→D4下落: VelZ=0 AccelZ=-0x90(强衰减), X改用VelX2, FlyLeft=8帧缓冲',
        '落地→D6收尾→再弹小跳(VelZ=0x038E AccelZ=-0x38 VelX=±1)接脚本0708E0(见206)',
        '特效环: 0x33/0x00D0; 落地音走0x6082段(含跨帧相位翻转, 详见C#注释)'],
       frames_of(0x70ACC), loopstart=False,
       frame_notes=lambda f, i: '★攻击帧' if f['data'] == 0x00040000 else '')
action(out, 206, '下上拳收尾小跳',
       ['D6 落地后弹起: 接浮空D=6(跳跃踢保持态), 脚本@0708E0'],
       frames_of(0x708E0), loopstart=False,
       frame_notes=lambda f, i: '★攻击帧' if f['data'] == 0x00040000 else '')

# --- 219 三段拳完整 ---
out.write('; 拳1+拳2+拳3 按时间线拼接(仅供预览; 连击窗口/抓投等语义见拆分版)\n;\n; 拳三段完整连击(预览)\n[Begin Action 219]\n')
idx = 0
for lev in range(3):
    off = struct.unpack_from('>h', mem, 0x70A2A + lev * 2)[0]
    for f in frames_of(0x70A2A + off):
        h, a = box(f['hurt']), box(f['atk'])
        if h:
            out.write('Clsn2: 1\n %s\n' % c2(h))
        if a:
            out.write('Clsn1: 1\n %s\n' % c1(a))
        out.write('219,%d, 0,0, %d\n; 拳%d段 帧%d%s\n'
                  % (idx, f['dur'] & 0x7FFF, lev + 1, idx,
                     ' ★攻击帧' if f['data'] == 0x00040000 else ''))
        idx += 1
out.write('\n')

# --- 220 下上拳完整 ---
out.write('; 下上拳脚本+收尾小跳 按时间线拼接(仅供预览; 物理参数见205注释)\n;\n; 下上拳完整含收尾(预览)\n[Begin Action 220]\n')
idx = 0
for f in frames_of(0x70ACC) + frames_of(0x708E0):
    h, a = box(f['hurt']), box(f['atk'])
    if h:
        out.write('Clsn2: 1\n %s\n' % c2(h))
    if a:
        out.write('Clsn1: 1\n %s\n' % c1(a))
    out.write('220,%d, 0,0, %d\n; %s%s\n'
              % (idx, f['dur'] & 0x7FFF, '主体' if idx < len(frames_of(0x70ACC)) else '收尾跳',
                 ' ★攻击帧' if f['data'] == 0x00040000 else ''))
    idx += 1
out.close()
print('air v2 written')
