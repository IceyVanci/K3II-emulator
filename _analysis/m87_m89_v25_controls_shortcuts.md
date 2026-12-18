# m87–m89 · v25.0 GFX 对标窗口显示：控制窗（模式拨盘/对焦按钮）+ 宿主键盘快捷键

> 日期：2026-12-19 凌晨场（03:19–03:29，Asia/Shanghai）；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`；上一里程碑 v24.0 `2872bac`/`08622d3`（572 tests）。
> 阶段：v24.0 的窗口基础（WindowLayout + float + body）之上，把预留的 `controls` 控制窗做成，并加宿主键盘快捷键（GFX Controls 的“宿主简化”）。仍只做**宿主窗口显示/交互**；不做图像后处理/光学/音频/语言/主题包。

## 0. 一句话

第三个独立面板 **控制窗（宿主 Controls）**：顶部状态摘要；**8 模式曝光拨盘**（点击圆点/环带、滚轮、◀▶ 上一/下一，改 `exposure_mode` 自动套 E-Dial 默认表）；**对焦方式 3 按钮**（AF.S/AF.C/MF，改 `focus` 示意值）；快捷操作（抓一帧/恢复手册示例/开合浮动屏幕窗/机身窗）；快捷键提示；边界说明。**宿主键盘快捷键**：F5 抓一帧、F6 浮动屏幕、F7 机身窗、F8 控制窗、`[`/`]` 前拨轮、`,`/`.` 后拨轮、Ctrl+R 恢复手册示例（主窗/面板 Toplevel 有焦点时；纯宿主，不向固件发键）。

## 1. 代码与行为

### 1.1 参数直设（`hostparams.py` / `realscreen.py` / `app.py`）
- `HostParams.set_value(key,value)`：key∈PARAM_SPECS，value 必须等于某档字符串；未知 key `KeyError`，非法值 `ValueError`，同值 False；只改 `_index`。
- `RealStatusSource.set_host_param(key,value)`：调 `set_value`；若 key==`exposure_mode` 且 changed → `host_dials.apply_mode_defaults()`（与 `adjust_host_param('exposure_mode')` 同契约；review M1 的对称）。
- `TkApp._set_param_value(key,value)`：调 screen.set_host_param；changed 时 `_refresh_param_labels` + `_refresh_dial_labels`（内含 `_refresh_controls_panel`）+ `_refresh_controls_panel`；状态栏『宿主参数：标签 = 值（仅 Status/Live View 示意重绘，非固件参数）』（exposure_mode 追加拨轮默认表文案）；cheap 源 capture(clean=False)。错误 → 『参数设置失败：…』False。
- `_refresh_controls_panel()`：若 `_panels['controls']` 存在调 `refresh()`；由 `_refresh_dial_labels` 末尾自动调用 → 任何参数/拨轮/模式/恢复变化后控制窗同步（隐藏时也更新控件；show 再 refresh）。

### 1.2 `ControlsPanel`（`k3ii/ui/controls_panel.py` + `controls_widgets.py`）
- Toplevel 标题 `PENTAX K-3 II · 控制窗（宿主 Controls）`；最终 CUA 实测 452×658；`WM_DELETE_WINDOW` → `app.close_panel('controls')`（隐藏可重开）。
- 顶部摘要：`当前：P · AF.S · 前→快门速度 / 后→光圈（宿主演示）`（`controls_summary()` 纯函数；实时读 `screen.host_params` 的 exposure_mode/focus + `screen.host_dial_rows()` 的 target_label）。
- **曝光模式拨盘**：`tk.Canvas 240×240`；`controls_widgets.py` 纯几何：`EXPOSURE_MODES=P,Sv,Tv,Av,TAv,M,B,X`（取自 `PARAM_SPECS`）、`DIAL_CENTER=(120,120)`、`DIAL_LABEL_RADIUS=80`、`DIAL_HIT_INNER=42`、`DIAL_HIT_OUTER=104`、`mode_dial_positions()`（P 正上，顺时针 45° 间隔）、`mode_dial_hit(x,y)`（环带内按角度取最近槽；中心/环外 None）、`mode_index/focus_index`。绘制：外环 + 中心圆 + 当前模式大字 + 8 个圆点（当前金色/其余深灰）。
- 交互：`<Button-1>` 命中圆点/环带→`_choose_mode_index`→`app._set_param_value('exposure_mode', 模式)`（自动 E-Dial 默认表+重绘）；`<MouseWheel>` delta>0 下一模式，否则上一；两个按钮 `◀ 上一模式` / `下一模式 ▶` 环绕（X→P→…）；中心/环带外只状态栏提示『点在模式拨盘环带外…』不改模式。
- **对焦方式**：`FOCUS_MODES=AF.S/AF.C/MF`（取自 `PARAM_SPECS['focus']`）；3 个按钮，active 金色 sunken / 其余深灰；`_set_focus(value)` → app `_set_param_value('focus', value)`（同值不重复 capture）；不操作真实镜头/对焦电机。
- **快捷操作**：`抓一帧`→`app.capture(clean=False)`；`恢复手册示例（全部 16 项）`→`app._reset_host_params()`（复位参数+拨轮目标）；`浮动屏幕窗 开/关`→`app.toggle_panel('float')`；`机身窗 开/关`→`app.toggle_panel('body')`。
- **快捷键提示**（`hint_label`）：`app.keybindings.shortcut_hint()` + 注『快捷键在主窗/各宿主面板有焦点时生效；只驱动宿主功能』；**边界标签**：『控制窗只改宿主示意值（非固件/机内状态、不写检查点/镜像）；模式/对焦只重画 Status/Live View 示意，不做真实 AE/AF』。
- 尺寸/排布：`size_hint` 同样返回 req + 2 宽 / 32 高（CUA 外框实测校正）；`move/hide/show/destroy` 与其它面板一致；`<KeyPress>` 绑 `app._on_keypress`（控制窗焦点也能快捷键）。

### 1.3 宿主键盘快捷键（`k3ii/ui/keybindings.py` + app 绑定）
- 默认 9 动作（`DEFAULT_ROWS`/`KeyBindings.rows()`）：

| action | 键（Tk keysym/chord） | 显示 | 作用（全宿主） |
|---|---|---|---|
| capture | F5 | F5 | 抓一帧（app.capture(clean=False)） |
| toggle_float | F6 | F6 | 开/关浮动屏幕窗 |
| toggle_body | F7 | F7 | 开/关机身窗 |
| toggle_controls | F8 | F8 | 开/关控制窗 |
| front_ccw / front_cw | bracketleft / bracketright | `[` / `]` | 前拨轮 -1/+1 格（应用其目标） |
| rear_ccw / rear_cw | comma / period | `,` / `.` | 后拨轮 -1/+1 格 |
| reset_params | Control-r（显示 Ctrl+R） | Ctrl+R | 恢复手册示例（16 项+目标） |

- `chord_from_event(keysym,state,ctrl_mask=0x4,shift_mask=0x1)`：单字符小写归一；Ctrl+字母忽略 Shift（大小写/键盘锁）；其余 Shift 保留（Shift-F5 不匹配 F5）；Ctrl+R 命中 `Control-r`。
- `KeyBindings`：`rows/actions/binding/chord_for_action/action_for_chord/action_for(keysym,state)`；`bind(action,keysym,ctrl=False,shift=False)`（重新绑定；chord 冲突 ValueError；未知 action KeyError）；`reset()`；`shortcut_hint()` 生成控制窗/文档提示。**无持久化**（进程内存；重启回默认）。
- TkApp：`keybindings=KeyBindings()`；仅当屏幕有 `host_param_rows`（realscreen）时 `root.bind('<KeyPress>', _on_keypress, add='+')`；三个面板 Toplevel `_build` 也绑 `<KeyPress>` 到同一处理器（面板焦点生效）。`_on_keypress`: `action_for(keysym,state)`→`_run_shortcut(action)`；未知返回 None。`_run_shortcut` 分发 capture/toggles/reset/turn；F 键不向固件/按键条发键。
- 帮助 `REALSCREEN_KEY_LEGEND` 追加一行快捷键说明（主窗帮助框现 6 行，随主窗高度增长）。

### 1.4 工具栏与 CLI
- 主窗 realscreen 工具栏在 v24 两个按钮后加 `控制窗`（现在三按钮：`浮动屏幕` `机身窗` `控制窗`）；主窗实测 971×1233（v24 918×1199；宽度+53，高+34 来自帮助快捷键行）。
- `run_ui.py`：新 `--controls-window`（与 --float-monitor/--body-window 独立）；docstring/help 更新；启动后 `app.open_panel('controls')`。`--realscreen` 帮助文案仍 v23 描述（后续可加 v24/v25 摘要，v25 文档/入口承载）。
- `WindowLayout` 的 `controls` 现已实装：`open_panel('controls')` 不再提示尚未实现；`_ensure_panel` 延迟创建 `ControlsPanel`。

## 2. 排布修正与四窗实测

- **v24 后发现的测量偏差**：面板 `size_hint` 原为 req+12×40，CUA 外框实测=req+2 宽 / 32 高（Tk req 不含标题栏/边框）；导致三面板+主窗按 1440 高屏右列总高超出 10px 而落入左上兜底，四窗重叠。
- **修正**：float/body/controls `size_hint` → `(req_w+2, req_h+32)`（回退值同步）；`app.arrange_panels` 调 `arrange_positions(..., gap=8, margin=4)`（仍默认 gap=12/margin=8 给纯 API/测试），三面板总高 440+8+312+8+658=1426 ≤ 1440-8=1432，右列可排。
- **四次真实窗口 CUA `getWindows()`（03:26，重启后）**：

| 窗 | x | y | w | h | 备注 |
|---|---:|---:|---:|---:|---|
| 主窗 | 33 | 26 | 971 | 1233 | bottom 1259；含三按钮与 3 行帮助 |
| 浮动屏幕 | 1018 | 10 | 515 | 440 | 右列 1；bottom 450 |
| 机身窗 | 1018 | 458 | 658 | 312 | gap 8；bottom 770 |
| 控制窗 | 1018 | 778 | 452 | 658 | gap 8；bottom 1436 ≤ 1440 |

→ 主窗 right 1004 → 面板 x1018（gap 14）；面板间垂直 gap 8；四窗在屏、无重叠。
- **CUA 截图（03:26，最新构建）**：`docs/images/k3ii-v25-main-with-windows.png`（971×1233，sha `AB17D1DA…49EE`）、`k3ii-v25-float-window.png`（515×440，`34ABE1FC…F869`）、`k3ii-v25-body-window.png`（658×312，`7954613A…C438`）、`k3ii-v25-controls-window.png`（452×658，`29A07FBF…A321`）。
- 检查控制窗标题修短（`曝光模式拨盘（点击/滚轮/◀▶；改 exposure_mode 宿主示意）`）后完整不截断；截图见上。

## 3. 测试与隐藏 Tk smoke

| 新增/更新 | 内容 |
|---|---|
| `tests/test_ui_hostparams.py` +2 → 10 tests | `HostParams.set_value` 合法/非法/同值；`RealStatusSource.set_host_param('exposure_mode')` 套模式默认/同值 False/invalid 异常；`TkApp._set_param_value` 同步参数标签/拨轮目标读数/控制窗 fake refresh/状态栏/非法值；set_host_param('focus')。 |
| `tests/test_ui_panels.py` 9 tests（改） | `controls` 已实装（fake 注入 open/close）；`--controls-window` 文案；保留；gap=8/margin=4 期望（1101/1312/642 等）。 |
| `tests/test_ui_keybindings.py` 5 tests（新） | 默认 9 行/chords/displays；chord_from_event 归一/Ctrl+Shift；每键 action_for；bind 冲突/同值/未知/reset/hint；TkApp `_on_keypress` 分发（F5–F8、括号、逗号句点、Ctrl+R、未知/Shift、重绑后旧键失效）。 |
| `tests/test_ui_controls_widgets.py` 4 tests（新） | 模式/对焦值来自 PARAM_SPECS；位置几何（8 槽/角度/半径）；命中每个槽/边界/中心/环外/角度舍入；summary 纯函数。 |
| `tests/test_ui_controls_panel.py` 2 tests（新） | ControlsPanel fake app：点/滚轮/◀▶/环绕/环外；对焦；快捷动作；无 host_params 源安全；refresh 无 Tk 安全；wm close 调 app.close_panel。 |
| `tests/test_ui_realscreen.py` | 31 tests（帮助新行不破坏旧断言；AST 白名单未变）。 |

- collect **585**（v24 572 + 13：hostparams 2 + keybindings 5 + controls_widgets 4 + controls_panel 2）；源 def **571**。
- focused：realscreen 31 + hostparams 10 + hostdials 10 + window_layout 9 + panels 9 + keybindings 5 + controls_widgets 4 + controls_panel 2 + matrix_keys 10 + keylabels 5 = **95 passed**。
- 隐藏 Tk smoke `_analysis/refs/v25_controls_smoke.py`：实际 `TkApp` + 隐藏 root；F6/F7/F8 依次打开三面板 `open_ids=('float','body','controls')`；ControlsPanel 建窗、20 dial items、焦点 AF.S 金色；点击 TAv 圆点 → TAv + 目标前快门/后光圈；滚轮 TAv→M→B；点圆心不改并提示；MF/AF.C 按钮 `.invoke()`；`]` 在 B（前未指派）False、`,` 后拨轮 F4.0、`.` F5.6、F5 capture；Ctrl+R 恢复 P/AF.S/1/4000/F5.6；F8 关→开；Ctrl+F8 unbound None；WM close 关；`_destroy_panels` 清空。
- 菜单提示/帮助/run_ui 文案更新；无字体 focused 待重跑（全量 gate 前）。

## 4. 诚实边界

- 全部为**宿主 Tk 控制窗/键盘快捷键**：模式/对焦/拨轮目标只改宿主示意值；非固件/机内状态，不写检查点/镜像/引擎；不做真实 AE/AF/曝光控制。
- 快捷键只在 realscreen 源绑定（非 realscreen 不启用）；作用于主窗/三面板 Toplevel 的焦点；不是全局热键、不向固件发键；无持久化/无按键冲突 UI（`bind` 仅纯 API）；F5/F6 等可能与外部工具惯例不同，已在帮助/控制窗注明。
- 控制窗拨盘是宿主自绘 8 点圆环（点击圆点/环带按角度取最近槽），不是无级旋转/真机模式盘；对焦按钮 3 个，不做 AF 区域/驱动/其他 GFX 控件。
- 面板排布使用 1440 屏的实测余量（gap=8,margin=4；4 个窗口 bottom 1436），更小屏/更高 DPI/任务栏只由纯 `arrange_positions` 的回退保证不越界（不在真屏穷举）；底部贴边 4px 可能被任务栏遮；未做用户可拖动后锁定/持久化。
- 不涉图像后处理等流程；未重跑 soak（未改引擎）。

## 5. 全量验证（提交前）

- **585 passed, 0 skipped, 1 warning**：首跑 `m87_gate_full_585.txt`（03:31:41–03:39:57）**457.51 s**（pytest 458.3 / verify_all 23.3 / verify_lv 13.2 / consistency 1.5），四项 **496.3 s**，AV 148；Tee 包装收尾因并发读取文件报 exit1，gate 输出完整。
- **干净重跑（Python wrapper，无并发读日志）** 03:43:4x–03:53:49：`sandbox_gate exit=0`；pytest **585 passed / 554.04 s**（554.9），verify_all 31.7、verify_lv 15.8、consistency 1.7；四项 **604.1 s**；AV 148；`_analysis/m87_gate_full_585b.txt`。
- collect 585 / 源 def 571；focused **95 passed**；无字体 **90 passed, 5 skipped**；doc audit 162/162/0；consistency 一致。
- verify_evening/selfcheck/demo/clean-clone 见 `PENTAX-K3II-收口-v25.0-2026-12-19.md` 与推进记录。
