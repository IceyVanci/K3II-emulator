# m80 · v23.0 独立虚拟前/后拨轮（HostDials + Tk 控件）

> 日期：2026-12-19 凌晨场；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`；基线 v22.0 `8abbe25`（541 tests）。
> 文件：`k3ii/ui/hostdials.py`（新，纯 Python）、`k3ii/ui/realscreen.py`（`RealStatusSource` 接线）、`k3ii/ui/app.py`（Tk 轮盘/交互）；测试 `tests/test_ui_hostdials.py`（10 tests；含复核回归）、`tests/test_ui_hostparams.py`（8 tests）。

## 0. 一句话

窗口下方新增 **两只各自独立的前/后虚拟拨轮**：各有自己的**目标参数**（16 项可循环 + 未指派）、**读数**、**指针角度**；
支持 **滚轮 / 横向拖动 / 轮心点击(重置该参数) / −+ 按钮 / 目标 ◀▶ / 目标复位**。全部是**宿主演示**：只重画 Status / Live View 示意值，不碰固件/机内状态。

## 1. 纯逻辑（`hostdials.py`，无 Tk、无引擎）

- `DIAL_ORDER=('front','rear')`、`DIAL_LABELS={前拨轮,后拨轮}`、`DIAL_SHORT={前,后}`、`DIAL_DEFAULTS={front:shutter, rear:aperture}`。
- `TARGET_CYCLE = PARAM_ORDER + (None,)`（16 参数 + 未指派；None 在最后）。
- `dial_angle(index, count)`：屏幕坐标 y 向下；`START_DEG=135`（左下），`SWEEP_DEG=270` → 0%=135°，50%=270°（正上），100%=405°（右下）；`count<=1` → 270°；index 越界 clamp。
- `DIAL_CENTER=(56,56)`、`DIAL_CENTER_HIT_RADIUS=20`、`dial_center_hit(x,y)`：仅落在轮心半径 20px 内的『点击』才重置；外环、轮缘、纯纵向拖动不算（独立复核 m3 修复）。
- `HostDials(params, targets=None)`：
  * `target(dial)` / `target_label(dial)`（None → `（未指派）`）；`assign(dial, key|None)` 返回是否变化（非法 dial/key → `KeyError`）。
  * `cycle_target(dial, step=±1)`：只在 `TARGET_CYCLE` 里循环（独立于另一只）；不改参数、不改屏幕。
  * `turn(dial, delta)`：只 `params.step(target, delta)`；target None → no-op；返回 changed。`reset_value(dial)`：轮心 → 只重置该 target 参数（None/已默认 → False）。
  * 目标改动不会丢值：front→wb 后改回 shutter，shutter 原值仍在。两只拨轮可独立，也可指向同一参数（同一 `HostParams`）。
  * `reset_target(s)`；`apply_mode_defaults(mode=None)`（m82，见 `m82_edial_mode_defaults.md`）。
  * `rows()`：dial/label/short/target/target_label/value/changed/index/count/angle/can_prev/can_next（None 占位：value=—、count=1、changed=False）。
- `RealStatusSource`：`host_dials=HostDials(host_params)`；`host_dial_rows()`、`turn_host_dial()`、`cycle_host_dial_target()`、`assign_host_dial()`、`reset_host_dial_target()`、`reset_host_dial_targets()`、`reset_host_dial_value()`、`apply_host_dial_mode_defaults()`；`info.host_dial_targets={'front':…,'rear':…}`；`adjust_host_param`/`reset_host_params` 的联动见 m82。

## 2. Tk 控件（`app.py` `_build_dials` / `_draw_dial_knob` / 事件方法）

- 位置：按键说明框下方、参数调节台上方；`LabelFrame` 标题写明『虚拟前/后拨轮（宿主演示 · 各自目标可循环 · 滚轮/横向拖动旋转 · 点轮心=重置所控参数；不写固件/机内状态）』。
- 每只：`Canvas 112×112`（外环 + 11 刻度 + 指针 + 中心 `前`/`后` 字；指针角度来自 rows.angle，改值/改目标即重绘）；右侧：`前拨轮 FRONT`、目标行（`目标 ◀ [快门速度] ▶`）、读数行（`[−] [1/4000] [+]`）、提示『滚轮 / 横向拖动 旋转 · 点轮心 = 重置所控参数』。
- 事件（各自绑定到自己的 dial）：
  * `<MouseWheel>`（Canvas + 读数 Label）：delta>0 → +1 格，否则 -1 → `_turn_dial`。
  * `<ButtonPress-1>/<B1-Motion>/<ButtonRelease-1>` 横向拖动：从按下 x 起，**每 16 px 一格**（`int(dx/16)` 累计差；收到就 `_turn_dial(delta)`）；趋势反向可回退；`_dial_drag` 状态独立 per dial。
  * 松手时若从未移动 ≥4 px 且无格数 → **轮心点击**：`_reset_dial_value`（只重置该拨轮目标参数；不碰另一只；全默认 → 状态栏『已是手册示例值』）。
  * `−`/`+` 按钮与滚轮同一调 `_turn_dial`。目标 `◀`/`▶` 调 `_cycle_dial_target`（不 capture，不改屏幕）；`_refresh_dial_labels()` 自动更新值/目标标签与指针。
- 按钮行：`套用 E-Dial 模式默认（按当前曝光模式）`（m82）、`拨轮目标复位（前→快门速度，后→光圈）`。
- 同步：`_step_param`（参数台 ±/滚轮）→ `_refresh_param_labels` + `_refresh_dial_labels`；`_turn_dial` → 两者；`_reset_host_params` → 两者；`_on_capture` 也刷新。`_turn_dial` 会 `capture(clean=False)`（cheap 源）；target/按钮不 capture。
- 状态栏：`宿主拨轮：前拨轮 → 快门速度 = 1/2000（仅 Status/Live View 示意重绘，非固件参数）`；target 改：`宿主拨轮：前拨轮 目标 → 白平衡（仅改宿主指派；转动后生效）`。

## 3. 独立性与交互验证（纯逻辑 + 隐藏 Tk smoke + 外部真实交互）

- `tests/test_ui_hostdials.py`（10 tests）：默认/独立 turn + clamp；target 循环/assign/None/reset；reset_value 只动 target 与角度几何 + `dial_center_hit` 边界；E-Dial 模式默认（m82 3 tests 起）；TkApp 无根接线（turn/wheel/target/reset）；drag/center-click（每 16px 一格、反向、<4px 轮心点击、外环不重置、纵向拖动不重置、重置 rear 不影响 front）；**复核回归**：`turn` 目标 exposure_mode 时套模式默认；reset_host_param/reset_host_params 钩子。
- 独立复核（`_analysis/m83_review_v23.md`）M1/m1/m2/m3 均已修复并回归：拨轮转到 exposure_mode 也自动套 E-Dial 默认；单键模式重置回套 P 默认；仅改过目标时 `reset_host_params()` 返回 True 并复位；轮心命中需半径≤20 且无位移。
- 隐藏 Tk smoke（`_HiddenTk` withdraw 根，不显示窗口）：`tabs=5`、16 个参数标签、两只 Canvas 各 16 个图元；`_step_param('exposure_mode',1)` → 前目标 `（未指派）`、后目标 `ISO`、值 `12800`；`_turn_dial('front',1)` → False（该模式默认未指派）；`_reset_host_params()` → `1/4000 / F 5.6 / 光圈`。
- **外部真实交互（非本轮脚本发出）**：窗口 `PENTAX K-3 II 固件模拟器 · 虚拟界面` 在 02:04–02:09 期间被外部（用户/桌面）操作：页面从 Status 切到 Live View，读数从默认 `1/4000、F 5.6` 变为 `1/250、F 8.0`，两只拨轮指针随之转动；用 CUA 窗口截图做只读观察记录（02:04、02:06 观察；未被我方重置；存 `docs/images/k3ii-realscreen-window-v23-user-liveview.png`）。此刻 `_analysis/frame_realscreen.png` 的 sha256 = `63481afa4517df9882053a75765331549c447299fe3dfecb3519c349031d9a2b`，与 `render_liveview(values={'shutter':'1/250','aperture':'F8.0'})` 的 PNG sha **完全一致**。→ 真实鼠标/滚轮交互确实驱动了拨轮与重绘（具体是滚轮还是拖动无法从截图区分）。
  * 我方在本窗口上**没有**发送点击（遵守用户正在使用的窗口不做输入）；上述证据是**外部真实输入**，不是我方脚本/CUA 自动化点击冒充。我方自动输入验证仅：纯逻辑单测 + TkApp 接线测试 + 隐藏 Tk smoke；v23 最新构建的官方窗口截图见收口。外部交互发生于 M82 前的 v23 构建（当时窗口已有双拨轮+16 参数；无 M82 按钮）。

## 4. 边界

- 宿主演示；不写检查点/镜像/引擎；非固件 E-Dial 采样/消费（C-Core 不可达，已结案）。
- 屏幕里画的 e-dial 弧线仍只是手册图元；可操作的是窗口下方的独立 Tk 控件，不是屏幕图元/机壳上的 `front.e_dial`/`top.rear_dial`。
- 指针角度 135–405° 仅为视觉示意（每格 ~19–20°、每档 ~7–39° 不等），不是真机刻度；中心显示 `前/后` 不是真机拨轮丝印。
- 轮心点击是宿主『重置所控参数』，不是真机拨轮按下功能（手册的 M 是绿键；GFX 的 center press 另属）；已明确写进界面/帮助。
- 未做：非线性的真实拨轮步进/加速、拨轮按下键义、组合键锁、手柄/键盘绑定（后续候选）。
