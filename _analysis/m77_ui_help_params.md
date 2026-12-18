# m77：窗口按键说明 + 宿主参数调节台（v22.0，2026-12-18 20:21–20:50 本机）

> 触发：用户试测反馈（20:21 本机）：“首先需要在窗口对按键进行更多的说明，其次当前缺失了能够调节参数的功能，似乎按键和波轮还不够”。
> 基线：v21.0 代码/测试 HEAD a8c0c18（536 tests；`--realscreen` 已有 A/LV/C 三变体与 11 键）。新 goal v22 `goal-ab70f9a2-393d-43a8-8dec-10630b484006`。

## 1. 解决什么

1. **窗口内常驻“按键说明”**：以前窗口只有按键短标签，AF/S1/S2/KEY91/4WOK 等含义、当前页哪些键无动作、屏幕上的弧线/拨盘不是可点控件都没有说明。现在按键条下方常驻说明框：标题随页面/Control Panel 变体变化，含当前页上下文 + **11 键逐键图例** + 屏幕弧线/拨盘为手册图元不可点提示 + 指向下方参数台。每次抓帧（换页/换变体）后自动刷新；其它界面源用通用逐键短说明。
2. **新增可直接调节参数的功能**：以前所有屏都是固定手册示例值，没有任何可改参数。现在窗口下方新增 **「参数调节（宿主演示）」** 台：**快门速度、光圈、ISO、曝光补偿** 四行，直接点 `−`/`+`（或在数值上滚轮）步进，`恢复手册示例` 清空；Status 屏、Live View HUD、Info selection 底层的示意值即时重画。不依赖按键或波轮，也不假称固件/机内状态。

## 2. 代码改动

- 新 `k3ii/ui/hostparams.py`（纯 Python，无 import/无机器访问）：`PARAM_SPECS`（快门 1/8000…1″ 14 档、光圈 F 2.8…F 22 7 档、ISO 100…25600 9 档、曝光补偿 -3.0…+3.0 13 档；默认 = 手册 Status 示例 1/4000、F 5.6、12800、+1.0）；`HostParams` 步进/端点 clamp/`changed_keys`/`reset`/`status_values`/`liveview_overrides`（光圈去空格、EV 加 `EV`）/`rows`。
- `k3ii/ui/realscreen.py`：`render_status(width,height,values=None)`、`render_liveview(...,values=None)`、`render_info_select(...,values=None)` 接受覆盖（未传/未调整逐字节不变：Status `efca484d9370`、Live View `c17401466729`、Info select `714bd8c72b58`）；`RealStatusSource.host_params`，`_render` 将参数用于 status/select/liveview；`info` 增 `host_params`/`host_param_overrides`；新 `host_param_rows()/adjust_host_param()/reset_host_params()/key_help_text()`；`REALSCREEN_KEY_LEGEND` 11 键图例。
- `k3ii/ui/keylabels.py`：`KEY_HELP`/`generic_key_help(order)` 给非 realscreen 源的通用逐键说明。
- `k3ii/ui/app.py`：`_build_help` 常驻说明框（逐键 + 上下文）；`_on_capture` 调 `_refresh_help()`；`_build_params`（仅当 screen 提供 `host_param_rows` 时显示，2×2 网格 + 恢复按钮）；`_step_param`/`_reset_host_params`（调 screen、刷新标签、状态栏提示、`capture(clean=False)`）；数值 Label 绑 `<MouseWheel>`。
- `run_ui.py`：`--realscreen` help 启动 mode 行说明新增说明框/参数台。
- `tests/test_ui_realscreen.py` AST allowlist 加 `hostparams`（纯本地无害模块；禁止 k3ii/unicorn/machine 仍保留）。
- 新 `tests/test_ui_hostparams.py`（5 tests）：HostParams 默认/步进/clamp/映射；动态文字与默认字节不变；RealStatusSource adjust/reset/info/LiveView PNG；help 上下文覆盖 + 通用兜底；TkApp 参数台接线（不建 Tk 根）。
- 文档/截图：README 顶部、本报告、收口/记录/计划/入口 v22；CUA 窗口截图 `docs/images/k3ii-realscreen-window-v22.png`。

## 3. 实测证据

- `pytest tests/test_ui_realscreen.py tests/test_ui_hostparams.py -q`（正常字体）→ **36 passed**（31+5）；无字体 → **31 passed,5 skipped**；`--collect-only` → **541**（源 def 527）。
- CUA 截图（800×907）：工具栏/屏幕/caption/11 键条/按键说明框/参数台全部可见；说明标题“按键说明 · Status Screen（状态屏）”，当前页上下文与 11 键图例显示完整；参数台 2×2 四行 + 恢复按钮可见。
- 真鼠标（Win32 mouse_event，窗口置前 + 命中守卫）点击 `快门速度 +`：`_analysis/frame_realscreen.png` sha 从 `efca484d9370` → **`c9d73ea3f1d7`**，与 `render_status(values={'shutter':'1/2000'})` 的 PNG sha 完全一致（动态重画生效）。
- 用户可测路径：`run_ui.py --realscreen` → 参数台点 −/+ 或滚轮 → 看 Status/切 LIVE 看 HUD 数值；DISP 进 Control Panel 后 4WR/4WL 变体；说明框随页更新。
- **诚实边界**：参数台是宿主示意值重绘（非固件/非机内状态；不保存）；只影响 Status/Live View/Info selection 的示意值；EV 条/图标、Control Panel/Playback 等仍手册示例；未调整时默认渲染不变；`render_status` 等默认 hash 用真实文字/像素核实。

## 4. 待收口/边界

- **全量 gate（20:37–20:45，v22 工作树）**：**541 passed, 0 skipped, 1 warning in 405.41 s**（pytest 406.1 s）；四项 **440.8 s**（verify_all 22.0 / verify_lv 12.1 / consistency 0.7）；**AV 148 行**；exit 0（`_analysis/m77_gate_full_541.txt`）。
- `verify_evening` exit 0 / 全部通过（`_analysis/m77_verify_evening.txt`）；selfcheck 全部通过；demo `--fast` exit 0；doc audit 162/162/0；consistency 一致（入口/README=541）。
- 尚未重新 soak（v22 未改引擎/固件，仅宿主 Tk/PIL/模块；v21 e67 3/3 覆盖引擎 536 tests；需要时可加跑 e68）。
- Tk 布局本身无自动化像素测试（CUA 截图 + 真鼠标点击验证）；说明框/参数台在不支持参数台的源（`--camera` 等）只显示通用说明、不显示参数台。
- 屏幕弧线/拨盘仍纯装饰（已说明不可点）；不实现真实曝光联动/拍摄参数计算。
