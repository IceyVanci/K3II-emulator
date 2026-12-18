# PENTAX K-3 II 固件模拟器 · 收口 v25.0（2026-12-19 凌晨场 · GFX 对标窗口显示：控制窗 + 宿主快捷键）

> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；持续到 11:30、不早停）。goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`（rev3；objective=v23 收口 + v24+ 窗口显示至 11:30）。
> 计划 [自主长程计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)；记录 [自主推进 v24.0](PENTAX-K3II-自主推进-v24.0-2026-12-19.md)；入口 [v25.0](PENTAX-K3II-当前入口-v25.0-2026-12-19.md)；报告 `_analysis/m87_m89_v25_controls_shortcuts.md`；上一段 [收口 v24.0](PENTAX-K3II-收口-v24.0-2026-12-19.md)（`2872bac`/`08622d3`；572 tests）。

## 0. 一句话

把 v24.0 预留的 `controls` 面板实装为 **控制窗（宿主 Controls）**：状态摘要 + **8 模式曝光拨盘**（点击/滚轮/◀▶；改 `exposure_mode` 自动 E-Dial 默认表）+ **对焦 3 按钮**（AF.S/AF.C/MF）+ 快捷操作 + 快捷键/边界说明；新增 **宿主键盘快捷键**（F5 抓一帧 / F6 浮动屏幕 / F7 机身窗 / F8 控制窗 / `[` `]` 前拨轮 / `,` `.` 后拨轮 / Ctrl+R 恢复手册示例；主窗/面板有焦点时；不向固件发键）；修正三面板+主窗排布（实测外框余量 req+2×32，gap=8 margin=4）四窗不重叠。**全为宿主窗口/宿主示意值；不做真实 AE/AF、不写检查点/镜像/引擎；不含图像后处理等流程。** 测试 572→**585**（+13）。

## 1. 交付

### 1.1 参数直设与同步
- `HostParams.set_value(key,value)`：合法档位直接设；KeyError/ValueError/同值 False。
- `RealStatusSource.set_host_param(key,value)`：改 exposure_mode changed 时自动 `host_dials.apply_mode_defaults()`；其它键直设。
- `TkApp._set_param_value`：screen 调用→参数表/拨轮/控制窗刷新→状态栏『宿主参数：…（仅 Status/Live View 示意重绘，非固件参数）』（模式追加默认表说明）→cheap 源 capture；错误状态栏『参数设置失败』。`_refresh_controls_panel` 在 `_refresh_dial_labels` 末尾自动调用。

### 1.2 控制窗 ControlsPanel（`k3ii/ui/controls_panel.py` + `controls_widgets.py`，新）
- 独立 Toplevel `PENTAX K-3 II · 控制窗（宿主 Controls）`（实测 452×658；隐藏可重开；`WM_DELETE_WINDOW`→`app.close_panel('controls')`）。
- 摘要 `当前：P · AF.S · 前→快门速度 / 后→光圈（宿主演示）`（`controls_summary` 纯函数；实读 hp + host_dial_rows）。
- 曝光模式拨盘：`tk.Canvas 240×240`；`EXPOSURE_MODES=(P,Sv,Tv,Av,TAv,M,B,X)`/`FOCUS_MODES=(AF.S,AF.C,MF)` 取自 PARAM_SPECS；`DIAL_CENTER=(120,120)`、`DIAL_LABEL_RADIUS=80`、命中环带 `[42,104]`；`mode_dial_positions()` 8 槽（P 正上顺时针 45°）；`mode_dial_hit` 角度最近槽，中心/环外 None；`mode_index/focus_index`。绘制外环+中心模式字+8 圆点（当前金/其它灰）。
- 交互：点击圆点/环带→`_choose_mode_index`→`app._set_param_value('exposure_mode', …)`（自动 E-Dial 默认表+刷新）；滚轮环绕上/下；`◀ 上一模式`/`下一模式 ▶` 环绕；中心/环外只提示『控制窗：点在模式拨盘环带外（请点某个模式圆点）』不改。
- 对焦 3 按钮 active 金/sunken：`_set_focus(value)` → `_set_param_value('focus', value)`；同值不重复 capture。
- 快捷操作：`抓一帧`（capture(clean=False)）、`恢复手册示例（全部 16 项）`（_reset_host_params）、`浮动屏幕窗 开/关`（toggle_panel('float')）、`机身窗 开/关`（toggle_panel('body')）。
- 快捷键提示（`app.keybindings.shortcut_hint()` + 焦点说明）；边界标签（宿主示意值/非固件/不写检查点镜像/不做真实 AE/AF）。
- 面板焦点 `<KeyPress>` 绑 app._on_keypress；尺寸 req+2/32 余量。

### 1.3 宿主键盘快捷键（`k3ii/ui/keybindings.py`，新 + TkApp 绑定）
- 9 动作/默认键（tables）：capture F5；toggle_float F6；toggle_body F7；toggle_controls F8；front_ccw `[`（bracketleft）；front_cw `]`（bracketright）；rear_ccw `,`（comma）；rear_cw `.`（period）；reset_params Ctrl+R（`Control-r`）。
- `chord_from_event(keysym,state)`（Ctrl 字母忽略 Shift；单字符小写；Shift-F5 不匹配 F5）；`KeyBindings.rows/actions/binding/chord_for_action/action_for_chord/action_for/bind/reset/shortcut_hint`；bind 冲突 ValueError、未知 action KeyError；无持久化。
- TkApp：`keybindings=KeyBindings()`；仅当 screen 有 `host_param_rows`（realscreen）时 root `<KeyPress>` → `_on_keypress`（action_from chord→`_run_shortcut`: capture / toggle_panel / _reset_host_params / _turn_dial）；三面板 Toplevel 都绑同一处理器；未知/未修饰返回 None；F 键不向固件/按键条发键。
- 帮助 `REALSCREEN_KEY_LEGEND` 追加快捷键行；`run_ui.py` 新增 `--controls-window`（docstring/help/启动后 open_panel('controls')）；工具栏 realscreen 加第 3 个按钮 `控制窗`。

### 1.4 排布/截图
- 面板 `size_hint` 由 req+12×40 改为 CUA 实测外框余量 **req+2 宽 / 32 高**；`arrange_panels(..., gap=8, margin=4)`；三面板右列总高 440+8+312+8+658=1426 ≤ 1432；四窗最终 CUA bounds：main (33,26,971,1233)、float (1018,10,515,440)、body (1018,458,658,312)、controls (1018,778,452,658) → 无重叠、bottom 1436≤1440。
- 截图 `docs/images/k3ii-v25-main-with-windows.png`（971×1233，`AB17D1DA…`）、`k3ii-v25-float-window.png`（515×440，`34ABE1FC…`）、`k3ii-v25-body-window.png`（658×312，`7954613A…`）、`k3ii-v25-controls-window.png`（452×658，`29A07FBF…`）。

## 2. 验证

| 项 | 结果 | 证据 |
|---|---|---|
| collect / 源 def | **585** / **571**（v24 572/558 +13） | 本轮实测 |
| focused | **95 passed**（31+10+10+9+9+5+4+2+10+5） | 本轮实测 |
| 无字体 focused | **90 passed, 5 skipped**（5 = realscreen 既有字体格式守卫） | 本轮实测 |
| 新增/改测试 | hostparams 8→10；keybindings 5；controls_widgets 4；controls_panel 2；panels 9 改 controls 实装/flag/gap；realscreen 31 | 报告 |
| 隐藏 Tk smoke | `v25_controls_smoke.py` 通过（F6/F7/F8 三面板、模式点击/滚轮/环绕/环外、对焦按钮 invoke、快捷键 9、F8 开合、WM close、destroy） | `_analysis/refs/`（ignored） |
| 真窗 CUA | 四窗 bounds 无重叠（上 1.4）；截图 4 张；控制窗标题不截断 | CUA `getWindows`/`getScreenshot` |
| 全量 gate（585） | **585 passed, 0 skipped, 1 warning**；首跑 03:31:41–03:39:57：457.51 s（pytest 458.3 / verify_all 23.3 / verify_lv 13.2 / consistency 1.5），四项 **496.3 s**，AV 148（`m87_gate_full_585.txt`；Tee 包装收尾遇并发读锁报 exit1，输出完整）；**无并发干净重跑** 03:43:4x–03:53:49（wrapper **exit 0**）：pytest **554.04 s**（554.9）、verify_all 31.7、verify_lv 15.8、consistency 1.7，四项 **604.1 s**，AV 148（`m87_gate_full_585b.txt`） | `m87_gate_full_585.txt` + `m87_gate_full_585b.txt` |
| verify_evening | **exit 0 / 全部通过**（9 段 16 项 OK；最终 03:42:58 本机） | `_analysis/m87_verify_evening.txt` |
| selfcheck / demo | `--selfcheck` **exit 0、自检结果全部通过**（4 源 OK）；`run_demo.py --fast` **exit 0** | `_analysis/m87_selfcheck.txt`、`m87_demo_fast.txt` |
| 文档门禁 | doc audit **162/162/0**；consistency **全部一致**（入口/README=585；源 def 571；全量 gate 内 consistency 1.5 s OK） | 本轮实测 |
| clean-clone | HEAD `6378556`：**zip 7,581,070 B；3932 = tracked 3930 + 2**；collect **585**（1.76 s）；selfcheck 全部通过（exit 0，3.8 s）；focused **95 passed**（exit 0，9.4 s）；`--fast` **48.4 s** 四项 OK（pytest SKIP，48.2 s）；demo `--fast` exit 0；副本 `F:\gfx100s-emulator\_audit_cleanclone_v25_final` | `_analysis/m87_clean_clone_v25_final.md` |

## 3. 诚实边界 / 未做

1. **宿主演示**：控制窗/快捷键/模式/对焦/拨轮目标/参数只改宿主示意值；不是固件/机内状态，不写检查点/镜像/引擎；不做真实 AF/AE/曝光/镜头动作。
2. 快捷键只在 realscreen 源绑定（非 realscreen 不生效）；作用于主窗/三面板 Toplevel 有焦点时（非全局热键，不向固件发键）；无重绑 UI/无持久化（`bind` 仅纯 API 已有测试）。
3. 模式拨盘是宿主自绘 8 点环（点击圆点/环带按角度取最近槽、滚轮/◀▶ 环绕）；不是无级旋转/真机模式盘。对焦只有 3 按钮，不做 AF 区域/驱动/闪光等更多 GFX 控件。
4. 排布按 2560×1440 实测（gap 8/margin 4；bottom 1436 贴近 1440、任务栏可能遮挡底部；更小屏/DPI 仅纯 `arrange_positions` 的兜底保证不叠，未真屏穷举）；面板位置不持久化/用户拖动后重排会回位（跟随主窗 Configure）。
5. 未做图像后处理/RAW/JPEG/光学/音频/六面机体/主题包/语言；`controls` 之外窗口仍只有 float/body；未重跑 soak（未改引擎；AV 148 基线）。

## 4. 文件地图

- 代码：`k3ii/ui/keybindings.py`（新）、`k3ii/ui/controls_widgets.py`（新）、`k3ii/ui/controls_panel.py`（新）、`k3ii/ui/hostparams.py`（set_value）、`k3ii/ui/realscreen.py`（set_host_param/帮助快捷键行）、`k3ii/ui/app.py`（`_set_param_value/_refresh_controls_panel/_on_keypress/_run_shortcut`、三按钮、controls 面板、gap=8/margin=4）、`k3ii/ui/panels.py`（size_hint/KeyPress）、`run_ui.py`（--controls-window）。
- 测试：`tests/test_ui_hostparams.py`（+2）、`tests/test_ui_keybindings.py`（新）、`tests/test_ui_controls_widgets.py`（新）、`tests/test_ui_controls_panel.py`（新）、`tests/test_ui_panels.py`（改）。
- 报告/截图/日志：`_analysis/m87_m89_v25_controls_shortcuts.md`、`m87_gate_full_585.txt`、`m87_verify_evening.txt`、`m87_selfcheck.txt`、`m87_demo_fast.txt`、`m87_clean_clone_v25_final.*`；`docs/images/k3ii-v25-*.png`。
- 文档：本文件、`docs/PENTAX-K3II-当前入口-v25.0-2026-12-19.md`、`docs/PENTAX-K3II-自主推进-v24.0-2026-12-19.md`（追加）、`docs/PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md` §9、README/审计摘要。
