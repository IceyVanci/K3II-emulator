# PENTAX K-3 II 固件模拟器 · 收口 v22.0（2026-12-18 晚场 · 窗口按键说明 + 宿主参数调节）

> 触发：用户 2026-12-18 **20:21** 本机试测反馈：“首先需要在窗口对按键进行更多的说明，其次当前缺失了能够调节参数的功能，似乎按键和波轮还不够”。
> 窗口：v21.0 代码/测试 HEAD `a8c0c18`（536 tests）；本轮新增工作树改动（提交见 `git log -1`）；goal `goal-ab70f9a2-393d-43a8-8dec-10630b484006` active → complete。
> 入口：[当前入口 v22.0](PENTAX-K3II-当前入口-v22.0-2026-12-18.md)；记录：[自主推进 v22.0](PENTAX-K3II-自主推进-v22.0-2026-12-18.md)；计划：[自主长程计划 v22.0](PENTAX-K3II-自主长程计划-v22.0-2026-12-18.md)；实现报告：`_analysis/m77_ui_help_params.md`。
> 上一轮：[收口 v21.0](PENTAX-K3II-收口-v21.0-2026-12-18.md)（m74–m76 + AV 148 根因）。

## 0. 一句话

按用户试测反馈在 `run_ui.py --realscreen` 窗口加入两件事：**(1) 常驻“按键说明”**（当前页/Control Panel 变体上下文 + 11 键逐键作用 + 当前页无动作项 + 屏幕弧线/拨盘只是不可点手册图元）；**(2) “参数调节（宿主演示）”台**（快门速度、光圈、ISO、曝光补偿；−/+ 按钮或滚轮；恢复手册示例；即时重画 Status/Live View/Info selection 示意值）。**只改宿主 PIL 重绘的示意值，不是固件/机内参数、不写入状态**；未调整时默认渲染逐字节不变。测试 **536→541**。

## 1. 交付

### 1.1 按键说明（v22）

- 窗口按键条下方常驻 `按键说明` 框：标题如“按键说明 · Status Screen（状态屏）”/“Control Panel · A 模式”/“Live View 面板”/“C 模式”/“Shooting Info Display selection”/“Live View 页”/Playback 各页；正文 = 当前页上下文（哪些键做什么、哪些键在本页无动作）+ **11 键逐键图例**（DISP、LIVE、PLAY、4WL 左、4WR 右、4WOK、AF、S1 半按、S2 全按、KEY90(MENU)、KEY91）+ “屏幕上的弧线/拨盘只是手册图元（装饰，不可点）；请用参数台”提示。
- 每次抓帧（换页/Control Panel 变体/Playback 页）后自动刷新；非 realscreen 源使用 `keylabels.generic_key_help` 通用说明，不显示参数台。
- 文件：`k3ii/ui/keylabels.py`（`KEY_HELP`/`generic_key_help`）、`k3ii/ui/realscreen.py`（`REALSCREEN_KEY_LEGEND`、`key_help_text()`）、`k3ii/ui/app.py`（`_build_help`/`_refresh_help`、`_on_capture` 调用）。

### 1.2 宿主参数调节台（v22）

- `k3ii/ui/hostparams.py`（纯 Python）：`HostParams` 四参数：**快门速度**（1/8000…1″，默认 1/4000）、**光圈**（F 2.8…F 22，默认 F 5.6）、**ISO**（100…25600，默认 12800）、**曝光补偿**（-3.0…+3.0，默认 +1.0）；步进、端点 clamp、changed_keys、reset、rows；`status_values()` 与 `liveview_overrides()`（Live View 光圈去空格、EV 加 EV 后缀；未调整的字段仍用手册 Live View 示例 1/2000、F2.8、1600、+1.7EV）。
- `k3ii/ui/realscreen.py`：`render_status/render_liveview/render_info_select` 增可选 `values` 覆盖（默认/未调整逐字节不变：Status `efca484d9370`、Live View `c17401466729`、Info select `714bd8c72b58`）；`RealStatusSource.host_params`、`_render` 接通、`info` 增 `host_params`/`host_param_overrides`、`host_param_rows()/adjust_host_param()/reset_host_params()`。
- `k3ii/ui/app.py`：窗口下方 `参数调节（宿主演示；点 −/+ 或滚轮；只重画本窗口 Status/Live View 示意值，不写入固件/机内状态）`；2×2 网格（每项标签 + `−` + 数值 + `+`）+ `恢复手册示例`；数值 Label 绑 `<MouseWheel>`；`_step_param`/`_reset_host_params` 调 screen、刷新标签/状态栏并 `capture(clean=False)`。
- `run_ui.py`：`--realscreen` help 与启动 mode 行同步说明新增的按键说明/参数台。
- 文档/截图：`docs/images/k3ii-realscreen-window-v22.png`（CUA 窗口截图，800×907）；README/入口/报告。

### 1.3 测试

- 新 `tests/test_ui_hostparams.py`（5 tests）：HostParams 默认/步进/clamp/映射；Status/Info/LiveView 文本与默认字节且参数改变后不同；RealStatusSource adjust/reset/info/LiveView PNG；key_help 上下文与 11 键覆盖 + 通用兜底；TkApp 参数台接线（无 Tk 根）。
- `tests/test_ui_realscreen.py`：AST allowlist 加 `hostparams`（该模块无 import、无机器访问；k3ii/unicorn/machine 仍禁）；其余 31 tests 不改。

## 2. 最终验证（v22 工作树）

| 项 | 结果 | 证据 |
|---|---|---|
| 全量 gate | **541 passed, 0 skipped, 1 warning in 405.41 s**（pytest 406.1 s）；四项 **440.8 s**（verify_all 22.0 / verify_lv 12.1 / consistency 0.7）；**AV 148 行**；exit 0 | `_analysis/m77_gate_full_541.txt` |
| focused | realscreen 31 + hostparams 5 = **36 passed**；无字体 **31 passed, 5 skipped**；collect **541**（源 def 527） | 本轮实测 |
| CUA/真点击 | 窗口 800×907 已截图；真实鼠标点 `快门速度 +`：`frame_realscreen.png` sha `efca484d9370`→`c9d73ea3f1d7` = `render_status(values={'shutter':'1/2000'})` 的 PNG sha | `docs/images/k3ii-realscreen-window-v22.png`；`_analysis/m77_ui_help_params.md` |
| verify_evening | exit 0、结论：全部通过 | `_analysis/m77_verify_evening.txt` |
| selfcheck / demo | 自检结果全部通过；`run_demo.py --fast` exit 0 | 本轮实测 |
| 文档门禁 | doc audit 162/162/0；consistency 一致（入口/README=541） | 收口后复跑 |
| clean-clone | HEAD 86babac：**3888 = tracked 3886 + 2**；collect 541；selfcheck OK；focused **51 passed**（4.01 s）；fast **33.9 s**；demo 0 | `_analysis/m77_clean_clone_v22_final.md` |

## 3. 诚实边界 / 未做

1. 参数台是**宿主示意值**：非固件/机内状态、不写入检查点/镜像、不改变按键固件采样/引擎/基线；只重画 Status/Live View/Info selection 的示意值。Control Panel/Playback 仍各自手册示例（Control Panel 不显示当前曝光值，本来就没有可对应的数值字段）；EV 条/指示灯/图标仍手册图元（不随 EV 数值移动）。
2. 未调整时默认输出逐字节不变（hash 已核）；只调过哪些参数，Live View 就只覆盖哪些字段（其余保持其手册示例）。
3. 屏幕上的弧线/拨盘仍是手册装饰（已写在说明/参数台提示中，不可点；**不是**可操作拨轮）；参数台用 −/+ 与鼠标滚轮。
4. 不重开已结案逆向；不改镜像/检查点/基线；AV 148 仍为已知基线（unicorn 2.1.4 TCG lazy-commit；根因见 v21 报告），v22 未改引擎、未重跑 3× soak；如需可另跑 e68。
5. Tk 布局没有自动化像素测试；以 CUA 截图 + 真鼠标点击 + TkApp 接线单测验证。

## 4. 文件地图

- 入口/记录/计划：`docs/PENTAX-K3II-当前入口-v22.0-2026-12-18.md`、`docs/PENTAX-K3II-自主推进-v22.0-2026-12-18.md`、`docs/PENTAX-K3II-自主长程计划-v22.0-2026-12-18.md`。
- 报告/截图：`_analysis/m77_ui_help_params.md`、`docs/images/k3ii-realscreen-window-v22.png`；日志：`_analysis/m77_gate_full_541.txt`、`_analysis/m77_verify_evening.txt`。
- 代码：`k3ii/ui/hostparams.py`、`k3ii/ui/realscreen.py`、`k3ii/ui/app.py`、`k3ii/ui/keylabels.py`、`run_ui.py`；测试 `tests/test_ui_hostparams.py`、`tests/test_ui_realscreen.py`。
