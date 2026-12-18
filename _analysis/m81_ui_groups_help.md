# m81 · v23.0 参数台分组改版 + 帮助 / run_ui 文案 + Tk 接线

> 日期：2026-12-19 凌晨场；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`。
> 文件：`k3ii/ui/app.py`（`_build_params` 改 `ttk.Notebook` 5 组 + 拨轮区接线）、`k3ii/ui/realscreen.py`（`host_param_groups`、帮助文案）、`run_ui.py`（docstring/help/mode 行）；`docs/images/k3ii-realscreen-window-v23*.png`。

## 1. 参数台（`_build_params`）

- 仍是 `LabelFrame 参数调节（宿主演示 · 16 项 / 5 组；−/+ 或滚轮；只重画本窗口 Status/Live View 示意值，不写入固件/机内状态）`；内部 `ttk.Notebook` 5 个 tab：
  * `曝光 (5)`：曝光模式、快门速度、光圈、ISO、曝光补偿；
  * `测光·对焦 (2)`：测光方式、对焦方式；
  * `色彩·效果 (4)`：白平衡、白平衡微调、自定义影像、数字滤镜/HDR；
  * `画质 (3)`：文件格式、JPEG 像素、JPEG 品质；
  * `驱动·闪光 (2)`：驱动模式、闪光模式。
- 每项仍 `label  [−]  value  [+]`；值 Label 绑 `<MouseWheel>`；点击调 `_step_param`（与 v22 同路径）；changed 橙色 `#ffd27f`；值回默认白色。
- 底部 `恢复手册示例（全部 16 项）` 按钮 → `_reset_host_params`（重置 16 值 + 拨轮目标随 P 默认 + 刷新参数表/拨轮/截图；文案含 16 项）。`ttk` 不可用时用外层平铺 grid 的 fallback（保留）。
- `screen.host_param_groups()` → `HostParams.group_rows()`（5 组）；`host_param_rows()` 16 行。

## 2. 拨轮区（详见 m80/m82）

- `_build_dials` 在按键说明框之后、参数调节台之前；两列 Canvas + 目标 ◀/▶ + 值 −/+ + 操作提示；底部按钮 `套用 E-Dial 模式默认（按当前曝光模式）`、`拨轮目标复位（前→快门速度，后→光圈）`。
- 状态栏反馈：转拨轮/轮心/参数台/切模式各有一句（含『宿主演示/非固件参数』）。

## 3. 帮助与入口文案

- `REALSCREEN_KEY_LEGEND` 末行改：`屏幕上的弧线仍是手册图元（装饰，不可点）；请用下方「虚拟前/后拨轮」与「参数调节（宿主演示）」：拨轮目标各自 ◀/▶ 循环 16 项，滚轮/横向拖动旋转，轮心=重置所控参数。` 并追加一行曝光模式 E-Dial 默认表说明（含『M 绿键未做』）。
- `key_help_text()`：Status 页 ctx 改为『可用下方虚拟前/后拨轮或参数台改 16 项宿主参数』；其余页上下文保持 v22；沿用 11 键图例（旧的 `不可点`/`参数调节`/各键子串仍存在）。
- `run_ui.py`：顶部 docstring `--realscreen` 行、argparse `--realscreen` help、启动 mode 行都改为 v23（独立虚拟前/后拨轮 + 5 组 16 项参数台；宿主演示；不写固件/机内状态）。

## 4. 验证

- focused：`tests/test_ui_realscreen.py` 31 passed（含 AST 白名单加 hostdials）；`test_ui_hostparams.py` 8 passed；`test_ui_hostdials.py` 10 passed（含复核回归）→ **49 passed**；无字体 **44 passed, 5 skipped**（与 v22 同 5 个字体格式 skip）；collect **554**。
- 隐藏 Tk smoke（`tk.Tk` 子类 withdraw，不显示窗口；stub session/bridge）：`param_notebook.tabs()` = 5，标签含 `(5)(2)(4)(3)(2)`；`_param_labels` = 16 键；两只 Canvas 各 16 图元；`_step_param('exposure_mode', 1)` → 前未指派/后 ISO、值 `—`/`12800`；`_turn_dial('front', 1)` 在该默认下返回 False；`_reset_host_params()` → 1/4000、F 5.6、后目标光圈。
- 真实窗口：见 `docs/images/k3ii-realscreen-window-v23.png`（最新代码，窗口截图）；外部真实交互截图 `docs/images/k3ii-realscreen-window-v23-user-liveview.png`（Status→Live View；1/250/F8.0；非我方输入，见 m80）。
- 全量/verify/selfcheck/demo/doc audit/consistency 见 m83 与收口。

## 5. 诚实边界

- Tk 布局无自动像素测试；以隐藏 Tk smoke、真实窗口截图与接线测试为证。
- 旧窗（用户 02:04–02:06 使用）是 M82 前的构建：缺 `套用 E-Dial 模式默认` 按钮与帮助最后一行；最终截图来自重启后的最新构建。
- 参数台只改宿主示意值；Control Panel/Playback 仍手册示例。
