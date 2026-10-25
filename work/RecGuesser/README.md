# RecGuesser —— 手工汇编 ROM 的静态发现工具包（cps2recomp 移植）

把 [cps2recomp](https://github.com/tmcleroy/cps2recomp) 的静态发现机制（guess.py：
指针表收割、after() 背靠背链、无害猜测）和本会话搭建的跳表管线收拢成一个独立目录。
设计原则沿袭 recomp：**敢猜、打标、不断言、靠证据晋级**——错猜只是带标签的死函数，
永不出现在"事实"层。

## 文件清单

| 文件 | 作用 |
|---|---|
| `RecGuesser.java` | 自包含静态发现：向量种子 → 指针表收割 → after() 链。全新导入的 ROM 零依赖可跑，全部产物打 `recguess-*` 标签 |
| `find_jump_tables.py` | 跳表定位（需要打点录像 edge 文件）：运行时目标反查表 |
| `find_jump_tables_static.py` | 跳表定位（纯静态，无需录像）：pc 相对形式从指令文本取基址 |
| `apply_weak.py` | 弱验证表应用 + 收集未触发代码入口 |
| `register_all_tables.py` | 三份 CSV 一次性注册（数据定型 + 引用 + writeOverride） |
| `JumpTableOneShot.java` | 跳表注册执行器（Ghidra 端） |
| `SwitchOverrideByOffsetData2.java` | 单点手修：吃 Array / 手输表项数 / 光标自动走查全表 |

## 用法（新项目流程）

```text
1. 导入 ROM，语言 68k-be；无需定义入口点
2. Ghidra 跑 RecGuesser.java（--limit ROM大小hex）       → 种子+表+链，全带标签
3. （可选）打点录像后跑 find_jump_tables.py / _static.py
4. register_all_tables.py 批量注册跳表
5. 单点疑难用 SwitchOverrideByOffsetData2 手修
```

执行路径：Java 文件需在 Ghidra 脚本搜索路径里（如 `G:\Users\Administrator\ghidra_scripts\`，
本目录是权威源，改完复制过去）；Python 文件直接跑，路径常量在文件头，换项目改三处
（ROM、edge 文件、limit）。

## 分层与晋级

- `recguess-seed/table/after` = 静态猜测层
- 录像导入（ImportPcTrace）后命中即晋级 executed（事实层）
- 误猜可整标签批量选中删除，或像 0xE1C00 案例那样定点清除
- 表项数=连续通过判定器的游程；保守子集注册，引用标记探索，硬停于已有指令

## 哲学（为什么社区没有这个东西）

黑盒静态分析"搞不定"跳表是真的——本工具包的每一分能力都来自 oracle：
已解码代码地图当判定器、录像当真值、无害猜测当容错。三者齐备则无解变查表。
