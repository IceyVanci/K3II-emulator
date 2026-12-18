# PENTAX K-3 II 固件模拟器 · 当前入口 v30.0（2026-12-19 凌晨场 · GFX 对标窗口显示：自动整理开关 + 全部开/关）

> **最新入口**（优先于 [v29.0 入口](PENTAX-K3II-当前入口-v29.0-2026-12-19.md)、[v28.0](PENTAX-K3II-当前入口-v28.0-2026-12-19.md)、[v27.0](PENTAX-K3II-当前入口-v27.0-2026-12-19.md)、[v26.0](PENTAX-K3II-当前入口-v26.0-2026-12-19.md)、[v25.0](PENTAX-K3II-当前入口-v25.0-2026-12-19.md)、[v24.0](PENTAX-K3II-当前入口-v24.0-2026-12-19.md)）。
> **v32 更正**：`--no-auto-arrange` 现在**显式 flag 优先于 prefs**（未给 flag 时用 prefs 的 auto_arrange；`TkApp(auto_arrange=None)`）；v30 当时『prefs 覆盖』说法作废，详见 [v32 入口](PENTAX-K3II-当前入口-v32.0-2026-12-19.md)。
>
> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；取本机时间、11:30 前持续推进不早停）。计划 [自主长程计划 v24.0（02:25→11:30）](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)。
> 上一段：[收口 v29.0](PENTAX-K3II-收口-v29.0-2026-12-19.md)（机身窗单面视图；`40f70bd`；607 tests）；本轮 **611 tests**；报告 `_analysis/m97_v30_window_actions.md`。

## 0. 现在是什么

- **自动整理开关** `auto_arrange`（默认开）：开=原行为（开面板/主窗移动缩放时自动重排）；关=主窗 `<Configure>` 与开面板都不自动重排，窗口保持手动位置；手动 `整理窗口`/F10 始终可用。控制窗新按钮 `自动整理：开/关（点此切换）`；CLI `--no-auto-arrange`；prefs JSON `auto_arrange` 持久化（旧 prefs 无字段→true；prefs 文件里的值优先于 CLI）。
- **全部开/关**：`close_all_panels()` 收起全部已开面板（只隐藏，可重开）；`open_all_panels()` 打开三只宿主面板；控制窗按钮动态 `收起全部面板`↔`打开全部面板`；状态栏反馈；自动整理关时全开不自动排（可点整理窗口）。
- 控制窗新按钮后 498×658（两行按钮仍完整；快捷键 3 行）；v30 四窗 origin 实测：main(33,26,1036,1240)、float(1083,10,515,440)、body(1083,458,790,312)、controls(1083,778,498,658) → 无叠、bottom1436；截图 `k3ii-v30-controls-window-origin.png`。
- **诚实边界**：只改宿主窗口管理；不是固件/相机窗口系统；不改屏幕/参数/主题；不写固件/镜像/检查点/引擎；无图像后处理。
- 测试 **611**（607 + 4：`test_ui_window_actions.py` 3 + controls_panel +1）；focused **121 passed**；无字体 **116 passed, 5 skipped**。

## 1. 怎么用

1. 主窗/控制窗照常。控制窗 `自动整理：开（点此切换）` 可关自动排布（状态栏说明）；再点开；或启动 `--realscreen --no-auto-arrange`；或用 `--prefs-file` JSON 的 `"auto_arrange": false`（持久化；旧文件无字段默认 true）。
2. 控制窗 `收起全部面板` → 三面板全隐藏（可再 `打开全部面板` / F6/F7/F8 单独开）；状态栏给出数目与提示。
3. 手动 `整理窗口`（主窗工具栏）/ 控制窗 `整理窗口` / **F10** 永远可按（不管自动整理开关）；自动整理开时全开后自动排一次。
4. 其余 v24–v29 功能不变（float/body/controls、主题、偏好、面板联动、机身单面 F11）。

## 2. 验证摘要（v30.0 收口前）

- 新/改测试：`test_ui_window_actions.py` 3（auto 门控/fake root、toggle 落盘/状态、open_all/close_all 计数/隐藏/不自动排 vs 自动排、run_ui flag 静态）；`test_ui_ui_prefs.py` 4（auto_arrange 默认/严格 bool/回退）；`test_ui_ui_prefs_app.py` 4（snapshot/save 含 auto_arrange）；`test_ui_controls_panel.py` 3（+ auto_btn/all_btn 动作与无能力安全）。
- collect **611** / 源 def **597**；focused **121 passed**；无字体 **116 passed, 5 skipped**。
- 隐藏 Tk smoke `_analysis/refs/v30_window_actions_smoke.py` 通过：auto_btn 开→关/落盘/Configure 不调度→开/调度；all_btn 收 3→打开 3，状态/prefs 对应（输出见报告 §2.1）。
- 真实 CUA（origin 四窗）：控制窗 498×658 新按钮完整无截断；四窗无叠；截图 `docs/images/k3ii-v30-controls-window-origin.png`（sha256 `4ED200C2…7CC`）。
- 全量 gate（611）/verify/clean-clone/文档门禁：见 [收口 v30.0](PENTAX-K3II-收口-v30.0-2026-12-19.md) / 推进记录。

## 3. 文档地图

- v30.0：本入口、[收口 v30.0](PENTAX-K3II-收口-v30.0-2026-12-19.md)、报告 `_analysis/m97_v30_window_actions.md`、截图 `docs/images/k3ii-v30-controls-window-origin.png`。
- v29.0：[收口 v29.0](PENTAX-K3II-收口-v29.0-2026-12-19.md)（`40f70bd`；机身单面；607 tests）；v28.0：[收口 v28.0](PENTAX-K3II-收口-v28.0-2026-12-19.md)（`edc6b50`；宿主偏好；603 tests）。
