# m66：审计文档更正 + 过期文案清理（2026-12-18 03:19–03:24 本机）

> 依据：独立审计 D1–D9 与 [对照复核](../docs/PENTAX-K3II-独立审计报告-对照复核-2026-12-18.md)；计划 v20.0 A2。

## 1. `docs/PENTAX-K3II-审计文档-2026-12-17.md` 更正（269→280 行；m66 后 HEAD 281）

- 头部插入「2026-12-18 审计后更正（必读）」块：M1、commit 26、clean-clone 口径、skip 行为条件、AV 148/124、字体、C20/C21 范围、D8/D9、独立报告过强处。
- 逐项改：
  - §0 第3/5/6/7 项 → 脚本覆盖范围/基本成立有保留/已补独立复审/AV；审计员一句话撤回“不影响三条硬声明”。
  - §1 对象 30→**26**（含审计提交 27）；审计快照 fast 36.1 s 注明三项 + pytest SKIP。
  - §2 HEAD 加被审快照 1a87b45 / c6e5e58 / 3e6fb9d / daa03d1；测试数按 530 快照 + m65 后 532；clean-clone 标执行时 36878c2（3807/3808）；soak e62 加 124 条 AV。
  - §5 C04/C06/C07/C08/C14/C19/C20/C21/C22/C24：skip 归因、verify_evening/doc audit 范围、clean-clone 口径、C14/C19 部分成立、C20 逐屏、C21 范围、独立复审更新、fast 措辞。
  - §6-1/2/9：不碰 Cpu 限定到渲染模块并写清 4 矩阵键 + 2 折叠键；占位大字逐屏；无字体断言失败。
  - §7 命令按 530→532 更新；§8 R1 AV、R3 已做 12-18 独立复审、R7 字体；§9 替换 v19 +22→**+21** 等；§10.1 commit 注释、§10.3 待办。
- 未改：独立审计报告原文；不改历史截图 sha；不改测试/基线；E54 旧词 0 未解释。

## 2. 陈旧文案 / 范围措辞（同一修复片）

- `run_ui.py:5`、`run_demo.py:5`：“系统 Python 3.13 已损坏”→ 项目解释器 = 系统 Python 3.13（见 README）。
- `run_ui.py:11,103,195`：“真机显示（路线A）”→“手册示意屏（路线 A）”；:107/:196 “Detailed 为 stub / Detailed stub”→ “Detailed Still 46 / Movies 28”。
- `k3ii/ui/realscreen.py:2,948`：标题同改；`Movies 28 项（m62）未画` → `见 render_pb_detail_movie()`。
- `tests/test_ui_realscreen.py` 标题 docstring；`README.md` 第309行、当前入口 §5-1 的 blanket “不碰 Cpu” 改为“渲染模块纯 PIL；--realscreen 整条运行仍启动 EmulatorSession，4 键矩阵采样，2 键折叠”；README/入口 “按环境跳过”→ `1 条行为条件跳过（test_host_fwstate.py:125）`。

## 3. 复核（03:20–03:24 本机）

```text
tests/test_ui_realscreen.py -> 27 passed in 2.22s
m41_doc_audit -> 162/162/0（未新增未解释）
consistency_check -> 全部一致（入口/README=532）
run_ui.py --help -> '手册示意屏（路线 A）'；无 stub / 已损坏 字样
```

## 4. 遗留 / 下一步

- 全量 532 gate 待 A3 完成后跑（m65/m66 尚未全量）。
- A3：skip 真断言、缺字体条件化、check_all 成功时打印 AV 计数、AST import 检查。
