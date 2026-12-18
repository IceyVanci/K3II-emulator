# PENTAX K-3 II 固件模拟器 · 收口 v21.0（2026-12-18 晚场 · 证据加固 + Control Panel 三变体 + AV 根因）

> 执行窗口：T0 **2026-12-18 18:41:55** 本机（用户：“继续进行长程自主任务”）→ 收口 **2026-12-18 20:00+** 本机；goal `goal-df67c384-ca39-4472-a6cd-47a942da3658` active → 完成时标 complete。
> 起点：v20.0 收口 HEAD `513a84f`（533 passed）。代码/测试 HEAD：**`a8c0c18`**（m76）。新入口：[当前入口 v21.0](PENTAX-K3II-当前入口-v21.0-2026-12-18.md)；记录：[自主推进 v21.0](PENTAX-K3II-自主推进-v21.0-2026-12-18.md)；计划：[自主长程计划 v21.0](PENTAX-K3II-自主长程计划-v21.0-2026-12-18.md)。
> 前序：[收口 v20.0](PENTAX-K3II-收口-v20.0-2026-12-18.md)、[审计文档](PENTAX-K3II-审计文档-2026-12-17.md)。

## 0. 一句话

v21.0 在 v20 收口后继续完成四件事：**m74** A 模式 31 次文字逐字段/bbox golden；**m75** `select_implemented` 增加 `host_demo_only` 明示；**m76** Control Panel 由 A 单屏扩展为 **A / Live View / C 三种近似变体**（A/LV 24/28、C 20/28；仅 `panel` 页 4WL/4WR 循环为宿主演示），测试 **533→536**；并把 **AV 148/run 从“根因未定位”推进到指令级根因**——unicorn 2.1.4 Windows TCG lazy-commit 的 first-chance **write AV**（91 `mem_map` + 57 `emu_start`，被 unicorn 自己的 VEH commit 4 MB 后重试；exit 0；**不改生产代码**）。

## 1. 时间线（本机 Get-Date）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 18:41:55 | 用户：“继续进行长程自主任务”；新 goal v21 active；HEAD 513a84f、533 tests、clean | 本文件/记录 |
| 18:43–18:49 | **A0 计划 + m74**：写 v21 计划；派 routea 设计 LiveView/C、av-investigator 调查 AV；实现 `PANEL_A_TEXT_GOLDEN`（31 条）+ bbox/归属/整图 sha | `_analysis/m74_panel_a_text_golden.md`；dd03ecf |
| 18:44–19:27 | **AV 调查**：最小复现、VEH 探针、静态指令定位（0x110a0/0x110d7）、全量 e66 栈解析 91+57 | `_analysis/m74_av_noise_investigation.md`、`_analysis/av21/` |
| 19:03–19:06 | **m75**：`pb_select` info 增 `host_demo_only: True`；`fields_drawn` 注释；测试断言；不增计数 | `_analysis/m75_info_field_semantics.md`；e3280d8 |
| 19:03–19:09 | routea 只读设计交付 LV/C 两屏+切换+验收（196→245 行报告） | `_analysis/m74_control_panel_live_c_design.md` |
| 19:10–19:23 | **m76**：LV/C 渲染、`panel_variant` 状态/复位、info、+3 tests（533→536）、预览/README/help/docstring | `_analysis/m76_panel_lv_c.md`；a8c0c18 |
| 19:24–19:32 | **m76 全量 gate**（a8c0c18）：536 passed, 0 skipped, 1 warning in 490.90 s；四项 532.2 s；AV 148 | `_analysis/m76_gate_full_536.txt` |
| 19:32:44–19:56:02 | **e67 soak**（a8c0c18，536 tests）：3/3；dur 504.88/491.66/400.80 s；AV 148/run；source_dirty [] | `_analysis/soak/e67/soak_result.json`、`m76_soak_e67.md` |
| 19:56–19:58 | `verify_evening` 16 OK；selfcheck 4 源 OK；demo exit 0 | `_analysis/m76_verify_evening.txt` |
| 20:00+ | 复核/整改（见 §4）、收口文档、最终验证、commit | 本文件、入口、记录 |

## 2. 交付

### 2.1 m74 A 模式证据加固（不增测试数）

- `_analysis/m74_panel_a_text_golden.md`；`tests/test_ui_realscreen.py::test_panel_a_mode_layout_and_ink_guards` 扩为：**31 条文字 golden**（field_id/文字/坐标/字号/TEXT|DIM/锚点）+ 每条 `d.textbbox` 必须落在自身 field rect 内 + 独立 `PANEL_A_RECTS_GOLDEN` + 整图 PNG sha `e0759a4e8bcd` + 24 ink floors + 外圈 0 + #5 高亮。
- 测试：realscreen 正常 28 passed（当时）；无字体 25 passed,3 skipped；collect 仍 533。A 输出未变。

### 2.2 m75 审计 API 语义清理（不增测试数）

- `info['host_demo_only']=True` 仅用于 `pb_select`（宿主 4WL/4WR/4WOK 演示，非固件 C/D/E）；`select_implemented=True` 历史字段保留兼容；Shooting Info Display selection 页面 `select_implemented=False` 且无该字段。
- `fields_drawn` 注释为 `DETAILED_*_IDS` 清单长度（manifest，不是逐次渲染计数）；报告/审计既有 caveat 仍在。

### 2.3 m76 Control Panel 三变体（+3 tests → 536）

- **A 模式**（m73）保持：24/28；A PNG sha `e0759a4e8bcd`（19956 B）逐字节未变；`CAPTION_PANEL`/`PANEL_A_*`/`PAGE_ORDER` 未动。
- **Live View 面板（LV）**：24/28；同 A rect，仅 #16 改人脸+四角取景括号（无 AF.S 文字）、#17 改 PEAK/OFF 两行；#5 高亮同 A；PNG `dcf0486b6de0`（19936 B）。
- **C 模式**：20/28（不画 5,10,11,12,13,14,19,22）；3 行×5 列（row3col5 空，无框/无 ink）；无宽值行；#23 Exposure Setting 首格高亮（页图推断）；#24/#25=10（麦克风/耳机）、#18 单徽标、#20 FHD、#26 30p、#28 飞机图标；PNG `acf18b8f0e38`（17108 B）。
- **切换**：仅 `page=='panel'` 时 4WR 前进/4WL 后退循环 A→LV→C→A；离开 panel（KEY8F/LIVE/PLAY）及回到 panel 均复位 A；status/select/liveview 上 4WL/4WR 仍 False；Playback 内 4WL/4WR 原语义不动；**宿主演示**，不是真机键义。
- **info**：panel 页带 `panel_variant`、`fields_drawn`(24/24/20)、`fields_total=28`、`variant_key='4WL/4WR (host demo)'`。
- **测试**：`test_panel_lv_mode_layout_text_and_ink_guards`（32 文字/24 ink/独立 rect/sha）、`test_panel_c_mode_layout_text_and_ink_guards`（23 文字/20 ink/20 rect/空白带/全非 BG 在 rect 并集/高亮/sha）、`test_panel_variants_switch_reset_and_info`；BFS 状态增 `panel_variant`（9 元组 4920 状态、caption 0 mismatch）。
- 预览：`docs/images/k3ii-realscreen-panel-lv.png`、`-panel-c.png`、`-panel-variants.png`（1472×386，sha `ada07d7de645`）；`_analysis/m76_refresh_panel_variants.py` 可重生成。
- 文案已注明：不是任一屏 28/28（A/LV 24、C 20；三屏并集 28）；C #23 高亮/部分值/图标为推断或近似；非像素级复刻、非固件像素。

### 2.4 AV 148 根因（v21 最大证据进展）

- 报告：`_analysis/m74_av_noise_investigation.md`（339 行）；证据 `_analysis/av21/`（脚本/真实 VEH JSON+日志；仅 ~391 KB）。
- **根因**：unicorn 2.1.4 Windows TCG 代码缓冲 **lazy-commit**：`MEM_RESERVE` 1 GB RWX，首次写未提交 4 MB 块触发 **first-chance write AV**；`unicorn.dll` 自注册 VEH（RVA `0x110a0`）→ `VirtualAlloc(fault, 0x400000, MEM_COMMIT, RWX)`（常量 `0x110d7`）→ `EXCEPTION_CONTINUE_EXECUTION` 重试成功。
- **148 = 91 `mem_map` + 57 `emu_start`**（e66 全量 stderr 按栈顶解析；`cpu.py:102` 81 / `secondcore.py:153` 9 / `test_cpsr.py:25` 1；emu_start 57）；真实 VEH 双文件 18 条（armv7 9 write / console 9）与 e66 对应 block 1:1。
- **可观测性**：仅 Python faulthandler 启用时打印；pytest.ini 默认 `-p no:faulthandler`，`check_all` 的 `-o addopts=` 重新启用；soak 显式 `-X faulthandler`。正常全量 exit 0、摘要完整。
- **不是事故**：全部 write、故障地址为 RESERVE/prot=0 的 4 MB 对齐块首、全部被恢复；e64/e65/e66/e67 共 12 次全量 run 均 148、661,798 B、exit 0。**调小 `UC_CTL_TCG_BUFFER_SIZE`（<4 MB）会把 first-chance AV 变真 OSError，禁用**。
- **决策**：不改生产代码、不全局关 faulthandler、不把 148 当失败；以 exit code + pytest 摘要 + 536 计数为主判据，148 作为已知基线计数、raw stderr 保留；如需展示过滤，必须 raw 原文照存。旧 crashhunt §6.1 的“栈顶固定 mem_map”已注明应更正为 91 mem_map + 57 emu_start（其 §0/§7 exit 0xC0000005 是另一机制，不受影响）。

## 3. 最终验证（v21 代码/测试 HEAD a8c0c18；文档收口后复跑另记）

| 项 | 结果 | 证据 |
|---|---|---|
| 全量 gate | **536 passed, 0 skipped, 1 warning in 490.90 s**（pytest 491.7 s）；四项 **532.2 s**；**AV 148**；exit 0 | `_analysis/m76_gate_full_536.txt` |
| e67 soak | **3/3**，每 run 536 passed；dur 504.88/491.66/400.80 s；mean 465.78；AV 148/run；source_dirty []；head a8c0c18 | `_analysis/soak/e67/soak_result.json`、`m76_soak_e67.md` |
| focused | `tests/test_ui_realscreen.py` **31 passed**；无字体 **26 passed,5 skipped**；collect 536 | 本轮实测 |
| 其它 | verify_evening **16 OK / 0 FAIL**；selfcheck 4 源 OK；demo exit 0 | `_analysis/m76_verify_evening.txt` |
| 文档 | doc audit **162/162/0**；consistency 全部一致（入口=README=536） | 收口提交后复跑 |
| 复核 | diff-reviewer `review_v21_m74_m76.md`：**无阻断**；D-1 活跃文档旧口径已在收口更新；N-1 floors 33.7–38.5% 已改 | 复核报告 |
| clean-clone | HEAD 94e0df5：**3879 = tracked 3877 + 2**；collect 536；selfcheck OK；focused **46 passed**（3.63 s）；fast **34.7 s**；demo exit 0 | `_analysis/m76_clean_clone_v21_final.md` |

## 4. 诚实边界 / 未完成

1. **Control Panel**：三屏均为宿主 PIL 近似，非像素级；C #23 高亮为推断；LV/C #16 人脸、C #24/#25 单位、#18 单徽标、#20 FHD 归属、#28 飞机/箭头、#20 质量星、#21 手形等为近似/推断；A/LV 24、C 20，绝非任一屏 28/28；4WL/4WR 切变体是宿主演示，不是真机键。
2. **AV**：根因已定位但**未消除**（unicorn 2.1.4 运行库设计，调用侧无安全解）；未对全量 536 逐条装 VEH 采 RVA（只有 2 文件真实 VEH + e66 全量栈解析构成）；未测其它 unicorn 版本；`UC_CTL_TCG_BUFFER_SIZE` 实验有真实失败风险、勿用。
3. **证据性质**：golden 测试/像素守卫是项目自测与自报；diff-reviewer 只读复核**不是外部第三方**；AV 根因为单机实验+静态分析（无 PDB/源码符号）。
4. **未做可选**：全量逐条 VEH RVA；日志展示层过滤；竖直版式/Electronic Level/Display Off；更高保真图标；AF 经 mode3 未验证。
5. 未改镜像/检查点/冻结基线；不重开已结案逆向；未伪造 UI 像素或固件行为。

## 5. 文件地图

- 入口：`docs/PENTAX-K3II-当前入口-v21.0-2026-12-18.md`；本收口；记录 `docs/PENTAX-K3II-自主推进-v21.0-2026-12-18.md`；计划 `docs/PENTAX-K3II-自主长程计划-v21.0-2026-12-18.md`。
- 报告：`_analysis/m74_panel_a_text_golden.md`、`m75_info_field_semantics.md`、`m76_panel_lv_c.md`、`m74_control_panel_live_c_design.md`、`m74_av_noise_investigation.md`、`m76_soak_e67.md`、`review_v21_m74_m76.md`。
- 预览：`docs/images/k3ii-realscreen-panel{,-lv,-c,-variants}.png`。
- 源文件：`k3ii/ui/realscreen.py`、`tests/test_ui_realscreen.py`、`run_ui.py`、`_analysis/m76_refresh_panel_variants.py`。
- 证据原始：`_analysis/av21/`（VEH 脚本/JSON/日志）；`_analysis/soak/e67/soak_result.json`；`_analysis/m76_gate_full_536.txt`。
