# m50：Live View（Standard Information Display）页 + LIVE 宿主演示键（拉伸项，已做）（2026-12-17 03:1x–03:2x 本机）

> 依据：`_analysis/m47_routea_manual_next.md` §2.2 / §4.2；官方手册 PDF p.13（印刷 p.11，txt 687–788）。
> 本轮 v18.0 G4（拉伸项；时间富余所以做）。前置 m48/m49（50f370d / bb61255）。

## 0. 一句话

新增第四屏 `render_liveview()`：480×320 的「Live View（Standard Information Display）」宿主示意——**背景是明确标注的占位**（渐变 + "LIVE VIEW placeholder (host drawn · no camera image)"），上叠 26 字段/手册示例值 HUD（P、AWB、HDR AUTO、1/2000、F2.8、1600、99999、+1.7EV、±0EV、RAW）；`--realscreen` 键条新增 **LIVE 宿主演示键**（不是真机 K 键；来自固件矩阵 group0 位7 / 开关 0x06 的 CSwitchTestMode 名 LIVE；点它走固件采样，再按回原页）。`KEY8F` 的三态循环不变（Live View 页时 DISP 不动作）。

## 1. 手册依据（PDF p.13 / 印刷 p.11）

- 26 字段原文（m47 §2.2；txt 688–750）：Exposure Mode / Flash Mode / Drive Mode / White Balance / Custom Image / Digital Filter/HDR Capture/Pixel Shift Resolution / Wireless LAN status / GPS positioning status / AE Metering / Shake Reduction/Horizon Correction/Movie SR / Battery level / Temperature warning / Electronic Level (horizontal tilt) / Electronic Level (vertical tilt) / Histogram / EV Compensation / EV bar scale / Operation guide / AE Lock / Shutter speed / Aperture value / Sensitivity / File Format / Card slot number in use / Image storage capacity / Face detection frame (when [Contrast AF] is set to [Face Detection])。
- 示例值（p.13 图；txt 751–788）：P、AWB、HDR AUTO、1/2000、F2.8、1600（ISO AUTO）、99999、+1.7EV、±0EV、RAW 等。
- 进入方式（手册 p.35）：按 K = Live View/REC 显示 Live View；再按 K 退出 → 本机没有 K 直读键；固件矩阵 group0 bit7 = 开关 0x06，CSwitchTestMode 名 **LIVE**（d_keysemantics §2.1/§3）。用其作**宿主演示入口**，并如实标注「不是真机 K 键」。

## 2. 实现

| 文件 | 改动 |
|---|---|
| k3ii/host/keypad.py | `MATRIX_KEYS` 加 `"LIVE": (0, 7)`（注释：group0 bit7 / 开关 0x06 / 固件名 LIVE；与真机 K 的对应是推断） |
| k3ii/ui/keylabels.py | `MATRIX_LABELS` 加 `"LIVE": "LIVE"`；新增 `REALSCREEN_KEY_ORDER = KEY_ORDER + ("LIVE",)`；`NAV_KEY_ORDER` 不含 LIVE（--camera 键条不变 11 键） |
| k3ii/ui/realscreen.py | 新增 `LIVEVIEW_ITEMS`（26 原文）、`LIVEVIEW_EXAMPLE`（手册示例值）、`CAPTION_LIVEVIEW`、`render_liveview()`（渐变+斜光带占位；顶部 HUD 1–11：P/闪电/叠帧/AWB/星形/HDR AUTO/Wi-Fi/GPS/测光圆/SR/电池；左缘温度计；右上水平仪/右缘垂直仪；左下直方图；右中 +1.7EV + EV 条；中央人脸检测框；底部 AE-L/1/2000/F2.8/1600 ISO AUTO/RAW/卡槽1/99999/±0EV；底注 ASCII host drawn/manual print p.11…）。`RealStatusSource`：CAPTIONS/SOURCES 加 liveview；`handle_key("LIVE")` 进入/退出（`_before_live` 记住原页，退出回原页）；`KEY8F` 仅在 status/panel/select 间循环（liveview 页返回 False）；`_render` 加 liveview 分支（info: fields=26, live_view_placeholder=True）；`_demo` 加 liveview 图。 |
| run_ui.py | `--realscreen` 时传 `key_order=REALSCREEN_KEY_ORDER`、`key_box=(640,132)`（第二行 LIVE）；help/模式/docstring 改四屏口径、注明 Live View 是占位 + LIVE 非真机 K 键 |

## 3. 测试

- `tests/test_ui_matrix_keys.py`：MATRIX_KEYS 期望加 LIVE (0,7)；镜像表回核加 id 0x06 → (0, 0x80) 与 b"LIVE" 名字串；真固件采样循环加 ("LIVE", 7) → `samples == 18`；keylabels 断言 REALSCREEN_KEY_ORDER 与 LIVE 不进 NAV。
- `tests/test_ui_realscreen.py` 新增 3 条：
  - `test_liveview_items_and_example_are_manual_text`：26 项 golden 全等；示例值 keys；caption 双标/占位/非固件像素。
  - `test_liveview_screen_renders_and_live_key_toggles`：`render_liveview()` 480×320 RGB 确定性；LIVE 进/退；退出回原页（status→…；panel→liveview→panel）；liveview 页 KEY8F/其它键不动作；info 标志。
  - `test_run_ui_wires_real_key_order_for_realscreen`：静态接线断言。
- 该文件 8→**11** 条；总收集 **513 → 516**。

## 4. 实测

- 聚焦：`pytest tests/test_ui_realscreen.py tests/test_ui_matrix_keys.py tests/test_ui_keylabels.py -q -o addopts=` → **26 passed**（1.77 s）。
- `pytest --collect-only` → **516 tests collected**（0.18 s）。
- 预览：`_analysis/refs/m50_liveview_preview.png`（gitignored，肉眼核对）：第一版直方图被底部条盖住、底部行偏挤 → 把直方图移到 (8,214)-(86,268) 并重排底部 token；第二版清晰可读（画面占位字样明显）。
- `check_all --fast` / consistency / selfcheck：见提交前复测与推进记录。

## 5. 诚实边界

- **Live View 背景不是取景**：模拟器没有相机输入/成像链路；只有 "LIVE VIEW placeholder" 渐变底 + 近似 HUD。
- 26 个字段名是手册原文；HUD 里的图标/位置/数字为**近似**（部分字段以图标/占位呈现）；示例值来自手册 p.13 图（非机内状态）；非固件像素、非真机截图。
- 入口 LIVE 是**宿主演示键**：固件名 LIVE/矩阵位是实测，但与真机「K=Live View/REC」的对应是推断；不宣称等同真机 K 键。
- Live View 页中 DISP 不动作（未定义真机行为，不编）；C/D 选择、放大等其它 Live View 交互未实现。
- 未改历史报告原文；未动其它屏幕的已有行为。
