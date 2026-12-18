# PENTAX K-3 II 固件模拟器 · 当前入口 v22.0（2026-12-18 晚场 · 界面可用性：按键说明 + 宿主参数调节）

> **最新入口**（优先于 [v21.0 入口-2026-12-18](PENTAX-K3II-当前入口-v21.0-2026-12-18.md)、[v20.0 入口-2026-12-18](PENTAX-K3II-当前入口-2026-12-18.md) 与更早）。
> 触发：用户 2026-12-18 20:21 本机试测反馈：“首先需要在窗口对按键进行更多的说明，其次当前缺失了能够调节参数的功能，似乎按键和波轮还不够”。goal `goal-ab70f9a2-393d-43a8-8dec-10630b484006`。
> 计划：[自主长程计划 v22.0](PENTAX-K3II-自主长程计划-v22.0-2026-12-18.md)；收口：[收口 v22.0](PENTAX-K3II-收口-v22.0-2026-12-18.md)；记录：[自主推进 v22.0](PENTAX-K3II-自主推进-v22.0-2026-12-18.md)。

## 0. 现在是什么

- 在 v21.0（536 tests）基础上，窗口内新增 **常驻「按键说明」**（当前页/Control Panel 变体上下文 + 11 键逐键图例 + 哪些键当前页无动作 + 屏幕弧线/拨盘图元不可点提示）与 **「参数调节（宿主演示）」台**（快门速度、光圈、ISO、曝光补偿，−/+ 按钮或滚轮；即时重画 Status 屏/Live View HUD/Info selection 底层）。
- **诚实边界**：参数台只改本窗口 PIL 重绘的示意值，**不是固件/机内参数**、不写入任何机器状态；只影响 Status / Live View HUD / Info selection 的示意重绘；Control Panel/Playback 仍是各自手册示例。未调整时默认渲染逐字节不变。
- **当前代码/测试**：v22 收口提交见 `git log -1`（父为 v21 收口 899229f）；测试 **541 项**（v21 536 + v22 新增 5）。

## 1. 窗口里怎么用

1. `run_ui.py --realscreen` 打开 800×907 窗口：上方工具栏 → 屏幕 → caption → 11 键条 → **按键说明** → **参数调节**。
2. 看「按键说明」：标题随页面/面板变体变化（Status / Control Panel A·LV·C / selection / Live View / Playback 各页）；内容列出 DISP、LIVE、PLAY、4WL/4WR/4WOK、AF/S1/S2/KEY90/KEY91 的作用及当前页无动作项。
3. 调参数：点 `−`/`+` 或把鼠标停在数值上滚轮。`快门速度` 1/8000…1″；`光圈` F 2.8…F 22；`ISO` 100…25600；`曝光补偿` -3.0…+3.0。点 `恢复手册示例` 清空。
4. 切回/进入 `Status` 或 `LIVE` 页即可看到新数值；`DISP` 进 Control Panel 后 `4WR 右`/`4WL 左` 仍循环 A→LV→C；`PLAY` 进 Playback（不变）。

## 2. 验证要点（详见收口）

- 单测：`tests/test_ui_realscreen.py` 31 passed；`tests/test_ui_hostparams.py` 5 passed → focused **36 passed**；无字体 **31 passed,5 skipped**；collect **541**。
- 真实 Tk 窗口（CUA 截图）确认：按键说明框/参数台可见；`快门速度 +` 真鼠标点击后 `frame_realscreen.png` sha 由 `efca484d9370`（默认）变 `c9d73ea3f1d7`（1/2000），与 `render_status(values=HostParams 1/2000)` 的 PNG sha 完全一致。
- **全量 gate（20:37–20:45）**：**541 passed, 0 skipped, 1 warning in 405.41 s**（pytest 406.1 s）；四项 **440.8 s**（verify_all 22.0 / verify_lv 12.1 / consistency 0.7）；**AV 148 行**；exit 0。`verify_evening` exit 0 / 全部通过；selfcheck 全部通过；demo `--fast` exit 0；doc audit 162/162/0；consistency 一致（入口/README=541）。
- 已知历史：AV 148/run 根因（unicorn TCG lazy-commit；91 mem_map+57 emu_start）见 [v21 收口](PENTAX-K3II-收口-v21.0-2026-12-18.md) 与 `_analysis/m74_av_noise_investigation.md`；v22 未改引擎。

## 3. 文档地图

- v22：本入口、[收口 v22.0](PENTAX-K3II-收口-v22.0-2026-12-18.md)、[记录 v22.0](PENTAX-K3II-自主推进-v22.0-2026-12-18.md)、[计划 v22.0](PENTAX-K3II-自主长程计划-v22.0-2026-12-18.md)、[m77 报告](../_analysis/m77_ui_help_params.md)。
- 上一轮：[v21 收口](PENTAX-K3II-收口-v21.0-2026-12-18.md)、[v21 入口](PENTAX-K3II-当前入口-v21.0-2026-12-18.md)。
