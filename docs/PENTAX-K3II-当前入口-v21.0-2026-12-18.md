# PENTAX K-3 II 固件模拟器 · 当前入口 v21.0（2026-12-18 晚场）

> **本文件为 v21.0 收口快照（536 tests；AV 根因已定位）；v22.0 已按用户试测反馈加入窗口按键说明 + 参数调节台（541 tests），最新见 [当前入口 v22.0](PENTAX-K3II-当前入口-v22.0-2026-12-18.md)。**

> **最新入口**（优先于 [v20.0 入口-2026-12-18](PENTAX-K3II-当前入口-2026-12-18.md) 与更早；后者保留为 v20.0 快照）。
> 执行窗口：T0 **2026-12-18 18:41:55** 本机（用户“继续进行长程自主任务”）；goal `goal-df67c384-ca39-4472-a6cd-47a942da3658` active → 收口。
> 计划：[自主长程计划 v21.0](PENTAX-K3II-自主长程计划-v21.0-2026-12-18.md)；收口：[收口 v21.0](PENTAX-K3II-收口-v21.0-2026-12-18.md)；推进记录：[自主推进 v21.0](PENTAX-K3II-自主推进-v21.0-2026-12-18.md)。

## 0. 现在是什么

- **v21.0 收口完成**：在 v20.0（513a84f；533 tests）基础上完成 **m74 A 模式文字/归属/bbox golden**、**m75 info 语义清理**、**m76 Control Panel Live View + C 模式两变体与 4WL/4WR 宿主演示切换**，并**定位 AV 148/run 根因**（不改生产代码）。
- 当前代码/测试 HEAD **a8c0c18**；收口文档提交见 `git log -1`；工作树 clean、无 Python 进程。

## 1. 硬数字（本机实测）

- **测试**：**536 项**；全量 **536 passed, 0 skipped, 1 warning in 490.90 s**（pytest 491.7 s；日志 `_analysis/m76_gate_full_536.txt`）。
- `check_all` 四项 **532.2 s**（verify_all 26.1 / verify_lv 13.7 / consistency 0.7）；**AV 148 行**；exit 0。
- **soak e67**（HEAD a8c0c18，19:32–19:56）：**3/3**，每 run 536 passed；dur 504.88/491.66/400.80 s（mean 465.78）；AV 148/run；`source_dirty_runs []`；`_analysis/soak/e67/soak_result.json`。
- `tests/test_ui_realscreen.py`：**31 passed**（正常字体）；无字体 **26 passed, 5 skipped**（wrap/A/LV/C/status ink 均显式 skip）。collect **536**（源 def 522）。
- `verify_evening` 16 OK / 0 FAIL；selfcheck 4 源 OK；demo `--fast` exit 0；doc audit **162/162/0**；consistency 全部一致。

## 2. v21 做了什么

| 里程碑 | 内容 | 结果/产物 |
|---|---|---|
| **m74** A 模式证据加固 | 31 次 `_text` 调用逐条 `(字段, 文字, 坐标, 字号, 色调, 锚点)` golden + bbox 必在所属 field rect 内；独立 rect golden、整图 sha 保留 | `_analysis/m74_panel_a_text_golden.md`；A PNG 仍 `e0759a4e8bcd`；不增测试数 |
| **m75** API 语义清理 | `pb_select` info 增 `host_demo_only: True`（明确只宿主演示，不是固件 C/D/E）；`select_implemented` 历史字段保留；`fields_drawn` 注释为清单长度非渲染计数 | `_analysis/m75_info_field_semantics.md`；不增测试数 |
| **m76** Control Panel 三变体 | A（24/28，不变）+ **LV 24/28**（同 A rect，仅 #16 人脸/角括、#17 PEAK/OFF）+ **C 20/28**（不画 5,10–14,19,22；3 行×5 列、row3col5 空、无宽值行；#23 高亮推断）。仅 **panel 页 4WL/4WR** 循环 A→LV→C→A（宿主演示）；离开 panel 复位 A；info 增 `panel_variant/fields_drawn/fields_total/variant_key` | `_analysis/m76_panel_lv_c.md`；+3 tests → 536；LV `dcf0486b6de0`、C `acf18b8f0e38`、variants `ada07d7de645` |
| **m74（AV）** | **148 = 91 `mem_map` + 57 `emu_start`**；unicorn 2.1.4 Windows TCG lazy-commit：1 GB RESERVE、4 MB commit；首次写未提交块 first-chance **write AV**，被 unicorn VEH 提交后重试；只在 faulthandler 启用时可见；exit 0 / 536 passed；**不改生产代码** | `_analysis/m74_av_noise_investigation.md`；`_analysis/av21/`；更新审计/旧 crashhunt 口径 |

## 3. 诚实边界 / 仍保留

- **不是任一屏 28/28**：A 24/28、LV 24/28、C 20/28；三屏并集 28 是分模式合计。
- Control Panel 是宿主 PIL 近似（非像素级、非固件像素）：C #23 高亮为页图推断；LV/C #16 人脸+角括为剪影近似；#24/#25=10（单位未辨）；#18 仅 1 徽标；#20 FHD 归 Movie Pixels；C #28 飞机图标；A/LV #28 仍借箭头占位（inferred）；#20 三星=质量推断；#21 手形→SR 文字；#3 ▶ 语义未知。
- **4WL/4WR 切变体是宿主演示**，不是真机按键；三面板由拍摄状态/拨盘决定，模拟器无该状态。
- **AV 148 不是已消除**：调用侧无安全解（`UC_CTL_TCG_BUFFER_SIZE` < 4 MB 会变真 OSError，勿用）；首选 exit code + pytest 摘要 + 148 基线计数；未对全量 536 逐条 VEH 采 RVA（只 2 文件真实 VEH + e66 全量栈解析 91/57 与逐条 1:1）；未测其它 unicorn 版本。
- 未改镜像/检查点/冻结基线；不重开已结案逆向；不把宿主近似写成固件像素/真机截图；单条断言/golden 不是外部第三方复核（diff-reviewer 只读复核无阻断；D-1 活跃文档口径已在本轮收口更新）。
- 未做（可选）：逐条全量 VEH RVA；日志展示层 AV 过滤（raw 保留）；竖直版式/Electronic Level/Display Off 屏；更多图标语义；AF 经 mode3 未验证。

## 4. 文档/证据地图

- **v21 收口**：[收口 v21.0](PENTAX-K3II-收口-v21.0-2026-12-18.md)、[自主推进 v21.0](PENTAX-K3II-自主推进-v21.0-2026-12-18.md)、[计划 v21.0](PENTAX-K3II-自主长程计划-v21.0-2026-12-18.md)。
- **审计/复核**：[审计文档](PENTAX-K3II-审计文档-2026-12-17.md)、[v21 复核](../_analysis/review_v21_m74_m76.md)、[m73 复核](../_analysis/review_v20_m73_fixes.md)。
- **报告**：`_analysis/m74_panel_a_text_golden.md`、`m75_info_field_semantics.md`、`m76_panel_lv_c.md`、`m74_control_panel_live_c_design.md`、`m74_av_noise_investigation.md`、`m76_soak_e67.md`。
- **预览**：`docs/images/k3ii-realscreen-panel.png`（A，`e0759a4e8bcd`）、`k3ii-realscreen-panel-lv.png`（`dcf0486b6de0`）、`k3ii-realscreen-panel-c.png`（`acf18b8f0e38`）、`k3ii-realscreen-panel-variants.png`（三屏合图 `ada07d7de645`）。
- **上一轮**：[v20.0 收口](PENTAX-K3II-收口-v20.0-2026-12-18.md)、[当前入口-2026-12-18](PENTAX-K3II-当前入口-2026-12-18.md)（v20 快照）。

## 5. 一指禅（复现）

```powershell
$PY = 'C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe'
& $PY -m pytest tests -q -o addopts=   # 期望 536 passed, 0 skipped；AV 148 行（-o addopts= 启用 faulthandler）
& $PY -u _analysis/sandbox_gate.py --fast
& $PY -u _analysis/sandbox_gate.py             # 全量 ~7–8.5 min；536 passed / 0 skipped / AV 148
& $PY -u _analysis/m41_doc_audit.py            # 162/162/0
& $PY -u _analysis/consistency_check.py        # 最优入口=536 / README=536
& $PY -u run_ui.py --selfcheck
& $PY -u run_demo.py --fast
```

## 6. 下一步（留给后续）

- 可选：全量 536 逐条 VEH RVA；日志展示层 AV 过滤（不关 faulthandler、raw 原文保留）；竖直版式/Electronic Level 等面板；Control Panel 图标语义更高保真。
- 不改动：固件/镜像/基线/检查点；不把 148 当失败，也不把“有 AV 行”当健康（看 exit/摘要/计数/栈形）。
