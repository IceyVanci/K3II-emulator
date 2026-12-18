# m76：Control Panel 的 Live View 与 C 模式两套变体 + 4WL/4WR 宿主演示切换（v21.0，2026-12-18 19:10–19:25 本机）

> 设计：`_analysis/m74_control_panel_live_c_design.md`（routea 只读，19:09）；实现 HEAD 基线 513a84f → dd03ecf/e3280d8；本报告落盘时 HEAD e3280d8 + 本工作树。
> 一句话：**Control Panel 三变体**：A（m73，24/28）+ **Live View 面板（LV，24/28；与 A 同 rect，仅 #16 人脸+角括、#17 PEAK/OFF）** + **C 模式（20/28；不画 5,10–14,19,22；3 行×5 列，第 3 行第 5 格空；无宽值行；#23 选中，推断）**。**三屏并集 28；不是任一屏 28/28**。

## 1. 实现

- `k3ii/ui/realscreen.py`
  - 新 captions `CAPTION_PANEL_LV` / `CAPTION_PANEL_C`、`PANEL_VARIANTS=("A","LV","C")`、`PANEL_CAPTIONS`；A `CAPTION_PANEL` 不动。
  - `PANEL_LV_IDS/OMITTED/SELECTED=5/FIELD_RECTS`（复用 A rect）；`PANEL_C_IDS`(20)、`PANEL_C_OMITTED_IDS`(8)、`PANEL_C_SELECTED_ID=23`、`PANEL_C_FIELD_RECTS`(20；行 y 64–112 / 116–164 / 168–216；底行 266–304)。
  - `render_panel(width,height,variant="A")`：新增 LV 分支只改 #16/#17；**A 默认分支操作/像素/文字调用完全不变**（PNG sha 仍 `e0759a4e8bcd`）。`render_panel_lv()` 调用 `render_panel(...,variant="LV")`（不再用覆盖式重画，文字捕获=最终 32 次）。
  - `render_panel_c()`：C 模式 20 格；#23 选中 2px TEXT 边+亮底(40,40,40)；#16 人脸+角括、#17 PEAK/OFF、#24 话筒+10、#25 耳机+10、#18 仅 1 徽标、#20 FHD 框、#26 30p、#21 SR ON、#28 飞机图标；图标自绘近似。
  - `RealStatusSource`：`panel_variant` 初始/复位 `"A"`；`_render('panel')` 按变体分派；`info` panel 页增 `panel_variant`、`fields_drawn`（24/24/20）、`fields_total=28`、`variant_key="4WL/4WR (host demo)"`。
  - `handle_key`：仅 **page=='panel'** 时 `4WR` 前进 / `4WL` 后退 循环 A→LV→C→A（宿主演示）；离开 panel（KEY8F→select、LIVE、PLAY）复位 A；`status/select/liveview` 上 4WL/4WR 仍 False；Playback 内旧语义不变。`PAGE_ORDER`/键条/InputBridge/固件均未动。
- `tests/test_ui_realscreen.py`：+3 tests → **536 collected**（源 def 522）：
  - `test_panel_lv_mode_layout_text_and_ink_guards`（32 文字 golden+bbox、24 ink floors、A rect golden、PNG sha `dcf0486b6de0`）；
  - `test_panel_c_mode_layout_text_and_ink_guards`（20 rect golden、23 文字 golden+bbox、20 ink floors、C 空白带/列5/全非 BG 像素均在 rect 并集、#23 高亮、PNG sha `acf18b8f0e38`）；
  - `test_panel_variants_switch_reset_and_info`（循环/复位/info/非 panel False）；`test_playback_caption_matches_state_for_all_reachable_states` 的 BFS state 增 `panel_variant` 并按 `PANEL_CAPTIONS[variant]` 核对 caption；既有 A 测试不改。
- 预览：`_analysis/m76_refresh_panel_variants.py` 生成 `docs/images/k3ii-realscreen-panel-lv.png`(19,936 B `dcf0486b6de0`)、`k3ii-realscreen-panel-c.png`(17,108 B `acf18b8f0e38`)、`k3ii-realscreen-panel-variants.png`(1472×386, `ada07d7de645`)；`k3ii-realscreen-panel.png` A 仍是 `e0759a4e8bcd`(19,956 B)。
- 文档同步：`run_ui.py --realscreen` help、`realscreen.py` 模块/类 docstring、README §0.5.2 行；README/入口计数 533→536（v21 工作树；全文收口时重写）。

## 2. 实测

- `pytest tests/test_ui_realscreen.py -q` → **31 passed**（正常字体；~2.4 s）；collect **536**。
- 无字体（WINDIR 无效）：**26 passed, 5 skipped**（wrap / A / LV / C / status ink 五处均 skip；正常字体 31 passed）。
- LV 内缩 3px ink：{1:1167,2:1259,3:189,4:558,5:1355,6:192,7:183,8:175,9:190,10:243,11:237,12:231,13:108,14:211,15:178,16:159,17:203,18:208,19:285,20:279,21:165,22:241,27:1435,28:78}；floors/actual 约 31.8–38.5%；外圈 ink 0；#5 顶边 (147,64)=TEXT；#6 顶边 (333,64)=EDGE。
- C 内缩 3px ink：{1:1119,2:786,3:189,4:650,23:300,6:192,7:208,8:175,9:190,16:159,17:203,15:178,24:196,25:221,18:129,20:376,26:212,21:165,27:1435,28:208}；floors/actual 约 33.7–38.5%；外圈 ink 0；空白带 (10,218..264) 与第 3 行第 5 列 0；全部非 BG 像素在 20 rect 并集内。选择高亮：(54,64)=TEXT,(54,66)=(40,40,40)；#6 (147,64)=EDGE,(147,66)=PANEL(26)。
- A PNG hash `e0759a4e8bcd` 未变；LV `dcf0486b6de0`、C `acf18b8f0e38`。

## 3. 与设计/边界的差异与诚实声明

- 设计 §3 建议 C 首行文字 y=84/85 等；实现按 rect 视觉居中微调（#6/#7/#8 AUTO/OFF y=88；#9 HDR y=77/OFF y=90；#17 PEAK y=128/OFF y=141；#24/#25 10 y=140；#20 FHD y=191；#26 30p y=192），属重排近似；测试 golden 以实际实现为准。
- **推断/近似**：C #23 首格高亮为页图推断；C #24/#25 值 10（单位未可辨）；C #18 仅 1 徽标（图无 2）；C #20 FHD 归 Movie Pixels；LV/C #16 人脸+角括为剪影近似；#28 C 为飞机图标、A/LV 仍为借用箭头占位（inferred）；#20 3 星=质量推断；#21 手形→SR 文字；#3 ▶ 语义未知。
- **边界**：不是 28/28 在任一屏；A/LV 24/28、C 20/28；三屏并集 28 是分模式合计。4WL/4WR 切变体是**宿主演示**，不是真机切面板键（手册三屏由拍摄状态/拨盘决定，主机无该状态）。非像素级复刻、非固件像素。
## 4. v21 收口验证（19:24–19:58 本机）

- **m76 全量 gate（19:24–19:32，HEAD a8c0c18）**：`pytest 536 passed, 0 skipped, 1 warning in 490.90 s`（491.7 s）；verify_all 26.1 / verify_lv 13.7 / consistency 0.7 → 四项 **532.2 s**；**AV 148 行**；exit 0。日志 `_analysis/m76_gate_full_536.txt`。
- **e67 soak（19:32:44–19:56:02，a8c0c18）**：**3/3 ok，每 run 536 passed**；dur 504.88/491.66/400.80 s（mean 465.78）；AV 148/run；source_dirty_runs []。`_analysis/soak/e67/soak_result.json`、`m76_soak_e67.md`。
- `verify_evening` 16 OK / 0 FAIL（exit 0）；selfcheck 4 源 OK；demo `--fast` exit 0；doc audit 162/162/0；consistency 一致（收口后复跑）。
- **diff-reviewer 复核**（`review_v21_m74_m76.md`）：**无阻断**；应修 D-1 仅“活跃文档旧口径”（收口更新入口/README/审计）；可选 N-1 floors 比例已改、N-2 已注。
- AV 148 根因：`_analysis/m74_av_noise_investigation.md`（unicorn 2.1.4 Windows TCG lazy-commit；148=91 mem_map+57 emu_start first-chance **write** AV；被 unicorn VEH 提交后重试，exit 0；不改生产代码）。
