# wofj 名称名牌系统 + 汉字码表机制 + 道具/武器全命名

> 数据源: work\wofj\program.bin (1MB 解密主 ROM) + G:\game\mame32\snap\wofj\0016-0025.png (字库页截图)
> + G:\wof\wt1 C# 复刻 (Cps1TilemapScriptRuntime / Cps1HudRuntime / Cps1MiscObjRuntime 的 ROM 直译注释)。
> 本文所有地址均为 68K ROM 地址。

---

## 1. 文本/字库机制(码表怎么读)

### 1.1 文本 = 16 位 tile 码词流

- 游戏全部文字(剧情/选人/HUD/名牌)以**16 位大端词**存放于 ROM, 词值 `0xD000-0xD9FF`。
- 词的低 12 位 = 字库 glyph 码; 高位 0xD = 调色板/属性位。
- **glyph 码为偶数, 每行 8 字**: 字 (行 r, 列 i) 的码 = `(r<<4) | (i<<1)`。
  F4 字库页截图的行标签 D150/D160... 即"行 r=0x15/0x16..."。
- 绘制时 0x0C36 把每个词展开成 2×2 个 8×8 tilemap 单元:
  `(码, 码+1)` = 上排左右, `(码+0x10, 码+0x11)` = 下排左右
  (即一个 16×16 汉字占 4 个 8×8 tile, 见 C# `写图形数据一次_对应ASM_0C36`)。
- 特例: `0xD020`=空格(空白砖), `0xD1B0`→半宽小字(D1B4/D1B5), `0xD46E`→特殊组合;
  **正码(bit15=0) = 单个 8×8 tile** (HUD 数字等), 绘制时 `-0x3000` 后只写一格。
- ASCII: D0 页低字节=ASCII 码 ('K'=0x4B→D04B, '-'=0x2D→D02D)。
  名牌里的英文名全用这条通道。

### 1.2 两大文本系统

| 系统 | 表 | 引用者 | 内容 |
|---|---|---|---|
| **贴图脚本** | 指针表 @0x693FC (118 项, int16 相对偏移) | 0x0A58/0x0A6E/0x0A92 | 命令流 {行,列,属性,次数,tile...}, 画选人/过关/继续/操作说明等整屏文字 |
| **名称名牌** | ENEMY_HUD_PROFILE_TABLE @0xE7F02 | 0x2C9C/0x2BBC (C# Cps1HudRuntime) | 敌将头像+竖排名; **道具/武器拾取时也显示**(见§2) |

贴图脚本已全量导出: `work\wofj\tile_scripts.txt` (118 脚本 247 命令)。
语料(原始词游程 416 段)导出: `work\wofj\text_decoded.txt` / `text_full.txt`。

### 1.3 汉字编号→字对照(截图 OCR, 部分行)

| 行 | 码区间 | 字 (0016/0017/0020/0021/0025 等 OCR) |
|---|---|---|
| 0x08 | D080-D08E | 五 虎 大 將 軍 黃 忠 |
| 0x09 | D090-D098 | 長 山 趙 子 龍 |
| 0x0A | D0A0-D0A6 | 關 興 張 苞 |
| 0x0B | D0B0 | 魏 延 |
| 0x0C | D0C0 | 馬 超 |
| 0x0D | D0D0-D0DA | 劉 備 關 羽 張 飛 |
| 0x0E | D0E0-D0E8 | 大 意 失 荊 州 |
| 0x0F | D0F0 | 白 帝 城 |
| 0x15 | D150-D15E | 正 宗 文 字 漢 ? 木 棍 |
| 0x16 | D160-D16E | 1 2 3 4 5 6 7 8 |
| 0x17 | D170+ | 9 % P |
| 0x58 | D580 | 呂 布 |
| 0x68 | D680+ | 蝦 ... |
| 0x6A | D6A0 | 風 調 羽 張 蘆 追 徐 昇 |
| 0x78 | D780-D78E | 新 野 城 迎 備 械 曹 軍 |
| 0x79 | D790 | 何 安 心 作 戰 武 行 遜 |
| 0x8A | D8A0+ | 銅 錘 落 日 |

(0x08-0x0F = 结尾文本字块: 五虎将名单+大意失荆州+白帝城; 0x15/0x8A 的
正宗/木棍/銅錘 等字与武器名的汉字写法对应。)
**缺口**: D180-D47F 主故事汉字块(0022/0023/0024 三张截图)只有零星 OCR,
全文解码需把这三张逐行转写(机制已全通, 纯 OCR 工作量)。

---

## 2. 名称名牌表 @0xE7F02 (本文件核心)

结构 (C# `绘制目标名称头像_2C9C` 直译):
```
NameId(字节偏移, 偶数) -> word 相对偏移 -> profile:
  +0  u16 头像/图标 tile (2×2)
  +2  u16 attr
  +4  u16 附加图标块 ×≤16 (0=结束; 大头像/武器图标拼块)
  然后 名字节流: 字节 = tile 低字节(ASCII), 0xFF = 列分隔/终止
  → 竖排两列文字 (如 KAKOU-/TON)
```

### 2.1 武将 (NameId 0x00-0x3A 区)

nid(=NameId/2): 00 KAN-U(関羽) 01 CHOU-HI(張飛) 02 CHOU-UN(趙雲)
03 KOU-CHUU(黄忠) 04 GI-EN(魏延) 06 CHOU-RYOU(張遼) 08 KYO-CHO(許褚)
09 KAKOU-TON(夏侯惇) 0C SOU-SOU(曹操) 0D RI-TEN(李典) 1D RYO-FU(呂布)
1A JUN'U-DOU 1B KAKOU-KETSU ...; 0x3B-0x5C = 中 Boss 群
(ZHANG/MA/YAN/GAN/JI/ZHONG/JIAO/XU/REN/DONG/SONG/JU/HUANG/LU/
ZHAO-XIONG/ZHAO-CHUI/ZHAO-SHEN/ZHAO-CHU/ZHAO-MING/MEI-LING/MEI-MEI/
FEI-FEI/LIU NIANG...) — 曹营武将拼音名+三美。

### 2.2 武器 (0x1E-0x39 区)

**ObjId2 道具资料表 @0x22394** (subtype 0-7 → [NameId, OBJ26动画]):
随机武器掉落表 @0x4EABC 掷 1-7 → **0x4EB1C 映射表** [u16 ObjId,u16 subtype]:
(0,3)=特殊 | (2,0)..(2,6) = ObjId2 subtype 0-6。⇒ **随机刀全在 ObjId2**:

| subtype | 名字 | 汉字 | 随机档位 |
|---|---|---|---|
| 0 | MURAMASA | 村正 | 掷1(不在随机表, 固定摆放) |
| 1 | MASAMUNE | 正宗 | 掷2 (类1/类2) |
| 2 | MURASAME | 村雨 | 掷3 (类1/类2) |
| 3 | KOTETSU | 虎徹 | 掷4 (全类) |
| 4 | KIKUICHIMONJI | 菊一文字 | 掷5 (全类) |
| 5 | HIRYU | 飛龍 | 掷6 (全类) |
| 6 | MASAKUNI | 正国 | 掷7 (全类) |
| (7) | ITEN | 倚天(剑) | 不在随机表 |

**ObjId3 武器参数表 @0x22522** (7 项, 斧锤类, 关卡/敌人固定掉落):
AXE(斧) / BATTLE AXE(戦斧) / HAMMER(木槌) / IRON HAMMER(鉄槌) /
MACE(銅錘) / UNI TONKACHI(ウニトンカチ) / SUI(錘? 名字仅3字母, 存疑)

**其余名牌武器** (关卡脚本特置, 不走随机): SEIRYU-TOU(青龍刀=关羽佩刀) /
DAI-ENGETSU-TOU(**大偃月刀**) / DORYU(土竜) / SEIKOU(青虹) / SHICHISEI(七星剣) /
EXCALIBUR(**圣剑**) / SAMURAI SWORD / AIKUCHI(匕首=投擲短剣) / KNIFE / SWORD /
KUSANAGI SWORD(草薙剣) / RITEN NO YARI(李典の槍)
(大偃月刀/圣剑 两条汉字名为用户更正, 2026-10-26)

### 2.3 道具 (0x5D-0x6E 区) — 拾取时同样显示名牌!

接线: ROM 0x221C0-0x221C6 `NameId = (OBJ26>>1) + 0xBA`, 而 OBJ26 = 道具N×4
⇒ **NameId = 0xBA + 2N** (nid = 0x5D + N):

| 道具N | 名字 | 出现途径 |
|---|---|---|
| 0 | **ROAST PORK 烤猪** | 随机表类0 ×1/32 (随机表里唯一的回复品!) |
| 1 | PEKING DUCK 北京烤鸭 | 固定摆放 |
| 2 | LOBSTER 蝦 | 固定摆放 |
| 3 | FISH 魚 | 固定摆放 |
| 4 | MEAT BUN 肉包 | 固定摆放 |
| 5 | TREASURE 财宝 | 随机表类0 ×5/32 |
| 6 | TREASURE 财宝(复用条目) | 随机表类0 ×8/32 |
| 7 | GOLD COIN 金币 | 随机表类0 ×10/32 |
| 8 | BOOK 书 | 随机表类1 ×12/32 |
| 9 | SCROLL 卷轴 | 随机表类1 ×12/32 |
| 10 | DORA 铜锣 | 固定 |
| 11 | MEAT BUN (复用) | 固定 |
| 12 | CHICKEN 烤鸡 | 固定 |
| 13 | BARBECUE 烤肉 | 固定 |
| 14 | GOLD MEDAL 金牌 | 固定 |
| 15 | SWITCH 开关 | 机关 |
| 16 | WOOD DOLL 木人 | 奖励关打木人 |
| 17 | BIRD 鸡 | 追鸡奖励 |

**设计事实**: 随机掉落全是"宝物+书卷", 唯一随机回复品烤猪仅 1/32;
所有好菜(鸭/蝦/鱼/包/鸡/烤肉)都是关卡脚本手工摆放 — 与"复现几秒实战"
方法论同源: 奖励结构是被导演精确编排的, 不是随机层的产物。

### 2.4 回复/分值数值

道具 N 的回复量/分值/精灵在 ObjId1 资料表(OBJ26=N×4 索引, 0x22180 初始化段
装载; 表地址与逐项数值见 items_and_effects.md §道具定义表 — 待补详表)。

---

## 3. 工具与产物索引

- `work\parse_tilescripts.py` → `work\wofj\tile_scripts.txt` (118 贴图脚本全解)
- `work\parse_names.py` → `work\wofj\name_profiles.txt` (名牌表 0x00-0x7F 全解)
- `work\decode_all2.py` / `decode_final.py` → `text_decoded.txt` / `text_full.txt`
- `work\find_text.py` / `scan_families.py` / `ptr_scan.py` (词族/指针反查)

## 4. 遗留

1. D180-D47F 故事主汉字块逐字转写: 截图齐全(0017/0022/0023/0024), 机制全通,
   但 16×16 小字的远程识图噪声大(本轮 0022 两半+0023+0024 的转写大多不可信,
   未并入映射)。可行替代: 字表页裁成单行小图逐张识别, 或用 C# 复刻直接
   截整屏文本(屏上 16×16 字放大后可读性远好于字库网格)。
2. "SUI"(nid 0x24) 三字母武器名的确切汉字
3. ITEN(0x27)/HIRYU(0x31)/MASAKUNI(0x32) 的汉字写法
4. 0xE2182 步长 0x100 的竖排名条结构细目(引用者 0x6DBE8=攻击参数表旁, 疑似
   每攻击的命中火花/武器图标索引, 未细究)
