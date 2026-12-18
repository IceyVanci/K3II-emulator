# PENTAX K-3 II 固件模拟器 · 当前入口 v25.0（2026-12-19 凌晨场 · GFX 对标窗口显示：控制窗 + 宿主快捷键）

> **最新入口**（优先于 [v24.0 入口](PENTAX-K3II-当前入口-v24.0-2026-12-19.md)、[v23.0 入口](PENTAX-K3II-当前入口-v23.0-2026-12-19.md) 及更早）。
> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能，不做图像后处理等复杂流程；准确取本机时间，11:30 前持续推进、不早停）。阶段计划 [自主长程计划 v24.0（02:25→11:30）](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)；本 v25.0 为其中第二段。
> 上一段：[收口 v24.0](PENTAX-K3II-收口-v24.0-2026-12-19.md)（窗口基础；代码 `2872bac`；572 tests）；本轮测试 **585 项**；实现报告 `_analysis/m87_m89_v25_controls_shortcuts.md`；进度 [自主推进 v24.0](PENTAX-K3II-自主推进-v24.0-2026-12-19.md)。

## 0. 现在是什么

- 在 v24.0（WindowLayout + 浮动屏幕窗 + 机身窗）之上，新增 **第三个独立面板：控制窗（宿主 Controls）**——状态摘要、**8 模式曝光拨盘**（P/Sv/Tv/Av/TAv/M/B/X；点击圆点/环带、滚轮、◀▶；改 `exposure_mode` 自动套 E-Dial 默认表）、**对焦方式 3 按钮**（AF.S/AF.C/MF，改 `focus` 示意值）、快捷操作（抓一帧/恢复手册示例/浮动屏幕窗开关/机身窗开关）、快捷键提示与边界说明。
- 新增 **宿主键盘快捷键**（主窗/三面板 Toplevel 有焦点时）：`F5` 抓一帧、`F6` 浮动屏幕、`F7` 机身窗、`F8` 控制窗、`[`/`]` 前拨轮、`,`/`.` 后拨轮、`Ctrl+R` 恢复手册示例。纯宿主动作，**不向固件发键**；只在 realscreen 源绑定。
- 新增参数直设 API（`HostParams.set_value` → `RealStatusSource.set_host_param` → `TkApp._set_param_value`）；改曝光模式仍自动套模式默认表；全窗同步。
- **排布修正**：面板 `size_hint` 改用 CUA 实测外框余量（req + 2 宽 / 32 高），`arrange_panels` gap=8 margin=4；四窗实测不重叠（main 971×1233 @(33,26) → right 1004；float 515×440 @(1018,10)；body 658×312 @(1018,458)；controls 452×658 @(1018,778)；bottom 1436 ≤1440）。
- **诚实边界**：全部仍是**宿主 Tk 窗口/宿主示意值**；不是固件/机内状态、不写检查点/镜像/引擎；不做真实 AE/AF；不含图像后处理/光学/音频/主题包；快捷键/控制窗只驱动宿主功能；无持久化。三面非六面。
- 测试 **585**（v24 572 +13）；focused **95 passed**；无字体 **90 passed, 5 skipped**（realscreen 既有 5 个字体格式 skip）。

## 1. 窗口怎么用

1. `python run_ui.py --realscreen [--float-monitor] [--body-window] [--controls-window]`；主窗工具栏：`浮动屏幕` `机身窗` `控制窗`（971×1233；帮助框追加了快捷键行）。
2. 控制窗：点 8 个模式圆点（或环带任意角度）→ 选最近模式；在拨盘上滚轮 → 环绕上/下一模式；`◀ 上一模式`/`下一模式 ▶` 环绕；圆心/环外不改并提示。模式变化自动套 E-Dial 默认表（P 前快门/后光圈；Sv 后 ISO；Tv 前快门；Av 后光圈；TAv/M 前后；B/X 后光圈）。
3. 对焦按钮：`AF.S`/`AF.C`/`MF` 直接 `_set_param_value('focus', …)`，只重画 Status/Live View 示意（State 屏 AF 文字随动）。
4. 快捷键：确保主窗或某个面板 Toplevel 有焦点。`F6/F7/F8` 开合对应面板（再按关）；`F5` 抓一帧；`[`/`]` 前拨轮 −/+ 格（按其当前目标；未指派 no-op）；`,`/`.` 后拨轮 −/+ 格；`Ctrl+R` 恢复 16 项+拨轮目标。主窗帮助框与控制窗内均列快捷键。
5. 控制窗的快捷操作按钮：`抓一帧`、`恢复手册示例（全部 16 项）`、`浮动屏幕窗 开/关`、`机身窗 开/关`。

## 2. 验证摘要（详见收口/报告）

- 新增/改测试：`test_ui_hostparams.py` 8→10；`test_ui_keybindings.py` 5（新）；`test_ui_controls_widgets.py` 4（新）；`test_ui_controls_panel.py` 2（新）；`test_ui_panels.py` 9（调整 controls 已实装/--controls-window/gap）；总计 +13 → **585**（源 def 571）。
- focused **95 passed**（31+10+10+9+9+5+4+2+10+5）；无字体 **90 passed, 5 skipped**。
- 隐藏 Tk smoke `_analysis/refs/v25_controls_smoke.py`：F6/F7/F8 开三面板；点击 TAv→TAv+目标更新；滚轮 TAv→M→B；对焦按钮 `.invoke()`；`]`/`,`/`.`/F5/Ctrl+R 分发；F8 关/开；WM close；destroy。
- 真实四窗 CUA（03:26）：bounds 见 §0；截图 `docs/images/k3ii-v25-{main-with-windows,float-window,body-window,controls-window}.png`（sha `AB17D1DA…` / `34ABE1FC…` / `7954613A…` / `29A07FBF…`）；控制窗标题不截断。
- 全量 gate（585）/verify/clean-clone/文档门禁：在 v25.0 收口前跑，结果见 [收口 v25.0](PENTAX-K3II-收口-v25.0-2026-12-19.md) / `_analysis/m87_m89_v25_controls_shortcuts.md`。

## 3. 文档地图

- v25.0：本入口、[收口 v25.0](PENTAX-K3II-收口-v25.0-2026-12-19.md)、报告 `_analysis/m87_m89_v25_controls_shortcuts.md`；截图 `docs/images/k3ii-v25-*.png`。
- v24.0：`PENTAX-K3II-当前入口-v24.0-2026-12-19.md`、[收口 v24.0](PENTAX-K3II-收口-v24.0-2026-12-19.md)、`_analysis/m84_m86_window_display.md`。
