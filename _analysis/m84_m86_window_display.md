# m84–m86 · v24.0 GFX 对标窗口显示基础：WindowLayout + 浮动屏幕窗 + 机身窗

> 日期：2026-12-19 凌晨场（02:50–03:0x，Asia/Shanghai）；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`（v23 收口后新阶段：对标 GFX 的窗口显示功能，持续至 11:30）。
> 基线：HEAD `21776c3`（v23 clean-clone 报告；代码/测试 `aeb9b14`，554 tests）。阶段任务：先不碰图像后处理/光学/音频等重流程，只做**独立宿主窗口/显示功能**。
> 参照：`_analysis/m78_gfx_controls_census.md`；GFX100S 手册 §1 Control Center / 多窗口 / Floating EVF + Pin / 主题切换 / Controls。只借窗口显示与交互架构，**不借**六面/贴图/语言/光学等重资产。

## 0. 一句话

在 v23 主窗（屏幕/11 键/帮助/双虚拟拨轮/16 参数台）之上，新增 **GFX 式独立窗口能力**：
1. **M84** `window_layout.py`（纯逻辑）：三只面板（float/body/controls）的 open/pinned/scale 状态 + 屏幕排布（右列/左列/下方/兜底）+ 主窗 `<Configure>` 防抖跟随；TkApp 面板管理（open/close/toggle/arrange/destroy；主窗关=面板销毁）。
2. **M85** `panels.FloatMonitorPanel`：独立**浮动屏幕/EVF 镜像窗**（图片来自主窗当前宿主屏，1×/2× 整数最近邻放大；Pin `-topmost` 置顶；抓一帧；关闭=隐藏可重开；跟随抓帧/换页/调参）。
3. **M86** `panels.BodyPanel`：独立**机身窗**（复用现有三面矢量机体 front/back/top + dark/studio 主题；背屏 LCD/EVF + 肩屏镜像主窗当前帧/状态；点击仅映射已证实的 `back.menu→MENU`、`back.af→AF`、`front.release→S1`，其余只显示未映射原因；按下 130 ms 反馈）。

**全部是宿主 Tk 窗口显示功能**：镜像画面仍是 v23 的宿主 PIL 示意/占位（2× 只是整数像素放大，不生成细节）；不是固件像素、不是真取景、不是相机硬件界面。未改引擎/固件/镜像/检查点；v23 默认主窗渲染/测试不回归。

## 1. M84 窗口管理公共层

### 1.1 `k3ii/ui/window_layout.py`（纯 Python，无 Tk）

- 常量：`WINDOW_ORDER=("float","body","controls")`；`WINDOW_LABELS`（浮动屏幕/机身窗/控制窗）；`WINDOW_DEFAULT_OPEN/PINNED/SCALE`（全关/未置顶/1×）；`WINDOW_BASE_SIZES={float:(480,320), body:(640,210), controls:(520,600)}`；`SCALES=(1,2)`；`panel_base_size(key,scale)`。
- `WindowLayout`：`is_open/open/close/toggle/open_ids`；`is_pinned/set_pinned/toggle_pin`；`scale/set_scale/cycle_scale`（只允许 1/2，非法 `ValueError`）；`rows`；`snapshot`；非法 key `KeyError`；构造可传 opened/pinned/scales。
- `arrange_positions(anchor, sizes, screen=(2560,1440), gap=12, margin=8)`：
  * 右侧一列（贴主窗右边；整列高放不下时整体上移，使 `y0=clamp(ay, margin, sh-margin-total_h)`）；
  * 否则左侧一列（列右缘贴主窗左边）；
  * 否则主窗下方一排（上移后若会压住主窗则放弃该策略）；
  * 否则从左上角逐行兜底（小屏/极端窗高；确定、非负、不叠）；返回 `{id:(x,y)}`。
- `overlapping_pairs(positions, sizes)` 测试辅助（含边缘相接不算重叠）。
- 逻辑都在 `tests/test_ui_window_layout.py` 9 tests 锁定（默认/rows、open/close/toggle、pin/scale 规则、构造覆盖、base size、右列+上移、左列、下方+兜底、稳定性/重叠诊断）。

### 1.2 TkApp 面板管理（`k3ii/ui/app.py`）

- `__init__`：`window_layout=WindowLayout`、`_panels={}`、`_panel_buttons={}`、`_last_capture=None`、`_arrange_job=None`；`root.bind("<Configure>", _on_root_configure, add="+")`。
- 工具栏在 `realscreen`（有 `host_param_rows` 的源）新增 **浮动屏幕**、**机身窗** 两个按钮（位于 自动 之后、状态栏之前；其它模式工具栏保持旧样）；`toggle_panel` 切换；主窗高度保持 1199，宽度因按钮 800→865→918（实测 CUA 边界；仍在 2560×1440 内）。
- `_ensure_panel(key)` 延迟创建对应 Panel；`open_panel(key, arrange=True)`：`WindowLayout.open`→`panel.show()`→推 `_last_capture` 帧、`_last_state`/shot→`arrange_panels()`→350 ms 后再排一次（mainloop 前首次宽未定）→状态栏『窗口：已打开「…」（独立宿主窗口；非固件界面）』。
- `close_panel(key)`：layout close + `panel.hide()`（只隐藏可重开，不销毁）→状态栏；`toggle_panel` 开/关。
- `arrange_panels()`：读主窗 `winfo_rootx/y/width/height` + screen；对 open 面板取 `size_hint()`（`req + 12×40` 以计 Tk 标题栏/边框；float 1×/2× 由自身 size 变化），调 `arrange_positions`，逐个 `move(x,y)`；返回 positions。
- `_on_root_configure`→160 ms 防抖 `_debounced_arrange`：主窗首次映射/移动/缩放时重排已开面板（无面板/关闭后 no-op）；解决首次 798 旧宽→float 贴太近（实测：修前 float x 与主窗外框重叠约 55 px；修后 CUA 边界 main x59 w918 → right 977；float x995（gap18）；float y83 h440 → bottom523；body y543（gap20））。
- `_on_capture`：保存 `_last_capture={path,caption,size}`→`_update_panels_capture()` 把帧推给现有面板；`_update_panels_state(state, shot)` 在 `_on_state` / `_fire_shutter` 后推给机身窗肩屏；`_destroy_panels()` 在 `TkApp.close()` 开头调用（主窗关 → 所有 Toplevel destroy）；隐藏 Tk smoke 验证 destroy 后 `_panels=={}`、`top=None`。
- 纯接线测试 `tests/test_ui_panels.py` 9 tests：fake panel/root 验证 open/close/toggle/状态栏/重复 open 不重复计数、未知/controls 未实现不崩、排布（含主窗靠右下→左列）、capture 推帧、state 推肩屏、parse configure 防抖取消/回调、多面板不重叠、run_ui 标志文本。

## 2. M85 浮动屏幕/EVF 镜像窗（`k3ii/ui/panels.py` `FloatMonitorPanel` + `float_caption`）

- 独立 `tk.Toplevel`，标题『PENTAX K-3 II · 浮动屏幕（宿主镜像）』；`WM_DELETE_WINDOW`→`app.close_panel('float')`（隐藏可重开）。
- 顶栏：`置顶 Pin：关（点此开）`/`置顶 Pin：开（点此关）`；`缩放：1×（点此切 2×）`/`2×（点此切 1×）`；`抓一帧`（调 `app.capture(clean=False)`）；旁注 `独立窗 · 宿主镜像（非固件）`。
- Canvas：`tk.PhotoImage(file=主窗 PNG)`；`scale=2` 用 `PhotoImage.zoom(2,2)` 整数最近邻放大到 960×640；无插值/无新细节；显示 `w×h×scale` 像素。
- 底部 caption：`float_caption(原屏 caption, scale)` = 原 caption + ` · 浮动镜像 N×（宿主绘制近似放大，非固件像素/非真取景）`；随页面 caption/变体变化。
- Pin：`top.attributes('-topmost', pinned)`；状态写入 `WindowLayout`，重开保留；scale 也记录在 WindowLayout，切缩放后重新渲染并 `app.arrange_panels()`（960×640 时右列可能放不下由 arrange 决定左/下/兜底）。
- `update_frame` 缓存最近 `(path,caption,size)`：即使隐藏/尚未建窗也缓存；重开立即显示。`show()` 重建/显示时用缓存渲染；`hide()` withdraw；`destroy()` 清引用。
- 隐藏 Tk smoke（`_analysis/refs/v24_float_smoke.py`）：按钮存在 `['body','float']`；open true / 再 open false；`pin_btn.invoke()`→topmost=1、文本开；`scale_btn.invoke()`→960×640、再 →480×320；toggle 关/开；destroy 清理。**实际 Tk 按钮 `.invoke()`**（不是只调内部方法）。
- 真实窗口：CUA 多窗口列表与截图（03:02–03:03）——三个 Tk Toplevel 同时在屏，浮动窗 515×440（含外框；客户区 1× 480×320），内容为主窗同样 Status 示意 + 底部镜像说明；不遮挡主窗（x995 vs main right 977）。

## 3. M86 机身窗（`k3ii/ui/panels.py` `BodyPanel` + `body_window_caption`）

- 独立 `tk.Toplevel`，标题『PENTAX K-3 II · 机身窗（宿主示意 · 三面）』；顶栏：`主题：dark（点此切换）`（在 dark/studio 间循环，复用 `body.theme_names()` 顺序）、`抓一帧`、提示`点击映射仅 back.menu→MENU / back.af→AF / front.release→S1；其它部位不映射`。
- 画布 640×210：`body.compose_parts((0,0,640,210), theme=theme)`（49 个图元，三面 front/back/top 矢量）→ `body_canvas.draw_body`；主题色 `theme_tokens(theme)['canvas']` 同步更新。
- 镜像：`back.lcd`（主背屏）与 `back.eyecup`（EVF）用当前主窗帧 `PhotoImage.subsample(k=subsample_factor(...))` 叠在对应矩形中心（不插值）；与主窗同步（`update_frame`）。
- 肩屏：`top.lcd` 用 `panel.shoulder_lines(state, max_lines=2|3, shot) + shoulder_layout` 画 T/F/K 或 S 行（与主窗肩屏同源；状态 `_last_state`/`shot` 由 app `_update_panels_state` 在状态轮询/快门后推入）。
- 点击：`hit_parts` 命中本窗 `_parts`；命中 → `pressed_parts` + `draw_body` 130 ms 反馈（`_raise_overlays` 保持镜像/肩屏在上）→ `keymap.key_for_body_part`：`back.menu→KEY90`、`back.af→AF`、`front.release→S1`；前者 + `front.release`/`top.shutter` 置 `app._pending_shutter=True`；然后 `app._press_key(key)`。其他部位（如 `back.play`）→ None，仅状态栏解释；空白也一样。不会伪造未映射键。
- 隐藏 Tk smoke（`_analysis/refs/v24_body_smoke.py`）：parts=49；mirrors 有 bodywin-lcd/evf；肩屏 2 项（T 8888 / S 3）；点击 `back.menu→KEY90`、`back.af→AF`、`front.release→S1` 且 `pending_shutter=True`、`back.play→None`；`theme_btn.invoke()` dark→studio 且镜像保留；关/重开；与 float 同开时 `open_ids=('float','body')`、位置分开（隐藏 smoke 无外框偏移，逻辑位置 y 差≥pad）。
- 真实窗口 CUA 截图：机身窗 658×312，主题 dark；可见三面（正面大标题 PENTAX/镜头/快门/前拨盘、背面屏镜像、顶面肩屏镜像）；caption 明示『三面机身（正/背/顶）· 主题 dark · 宿主矢量示意（非贴图/非固件）；屏与肩屏为主窗镜像（非固件像素）』。

## 4. 验证（v24.0 提交前）

| 项 | 结果 | 证据 |
|---|---|---|
| 全量 gate（572） | **572 passed, 0 skipped, 1 warning in 386.54 s**（pytest 387.2 / verify_all 21.8 / verify_lv 11.6 / consistency 0.7）；四项 **421.3 s**；**AV 148**；exit 0 | `_analysis/m84_gate_full_572.txt` |
|---|---|---|
| 新增单测 | `test_ui_window_layout.py` **9 passed**；`test_ui_panels.py` **9 passed**（fake panel/root，无真 Tk） | 本轮实测 |
| focused | realscreen 31 + hostparams 8 + hostdials 10 + window_layout 9 + panels 9 + matrix_keys 10 + keylabels 5 = **82 passed**（exit 0）；无字体子集（hostparams/hostdials/window_layout/panels）36 passed | 本轮实测 |
| collect / 源 def | **572 tests collected**（v23 554 + 18）；源 def **558** | `pytest --collect-only`；脚本 |
| 隐藏 Tk smoke | float 与 body 均通过（`invoke()` 实际按钮回调；见 §2/§3） | `_analysis/refs/v24_float_smoke.py`、`v24_body_smoke.py`（gitignored refs） |
| 真实窗口 | 主窗 918×1199（+2 按钮）；float 515×440；body 658×312；无重叠布局（x59 main right 977 / float x995 / body y543） | CUA `getWindows()` + 截图（03:02–03:03） |
| 截图 | `docs/images/k3ii-v24-main-with-float.png`（sha256 `DEB26832D9B3B738E13A4596D213529726868CBDF976EBAE0B8B973EA83D9FF6`，918×1199）；`k3ii-v24-float-monitor.png`（`EEB5C780…C113B47`，515×440）；`k3ii-v24-body-window.png`（`7954613A…49C438`，658×312） | CUA window screenshots |
| 默认屏渲染/引擎 | 未改 realscreen 渲染/参数/固件/引擎；v23 既有测试保留（全量门禁在 v24 收口前跑） | 全量日志见推进/收口 |

## 5. 诚实边界 / 未做

- 三只面板都是**宿主 Tk 窗口**；镜像/机体/肩屏仍是宿主绘制/矢量示意，不是固件像素、不是实拍/实时取景、不写镜像/检查点/引擎。
- 仅 **三面**机体（正/背/顶），不是 GFX 六面；没有贴图/主题包/语言/音频/光学；不追 GFX 重资产。
- `controls` 控制窗在 WindowLayout 中预留但尚未实现（`open_panel('controls')` 返回 False 并提示『尚未实现』）；v25 再做。
- 机身窗点击只映射 3 个已证实键；`top.shutter` 与 `front.release` 共用同一物理快门，但 keymap 只映射 front.release（top.shutter 仍按旧 UNMAPPED_NOTE）；其它部位不猜。
- 实输入：本轮真实窗口验证为 CUA 只读截图/窗口观察 + 隐藏 Tk 的 `.invoke()`；未在本轮自动发送系统鼠标点击（外部真实输入见 v23 m80）。
- 无 Tk 布局自动像素测试；用 fake root 接线测试 + 隐藏 Tk smoke + CUA 截图；Tk 标题栏/边框尺寸用 `+12×40` 经验余量（实测无重叠；不同主题/DPI 未穷举）。
- v24 全量 gate 已跑（见 §4；572 passed / 386.54 s / 四项 421.3 s / AV 148）；verify_evening/selfcheck/demo/clean-clone 见推进记录/收口（v25 WIP 临时移出后提交 v24，保证提交=可复现 572 tests）。
