# PENTAX K-3 II 固件模拟器 · 收口 v24.0（2026-12-19 凌晨场 · GFX 对标窗口显示基础：浮动屏幕窗 + 机身窗）

> 触发：用户 2026-12-19 02:23 新指令（『根据方案继续推进…当前阶段性目标=对标GFX的窗口显示功能单独功能，暂时不需要更复杂的例如图片后处理等流程…准确获取本机时间在11:30前自主推进，到点再收尾，不要早停』）。
> goal：`goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`（rev3；objective=v23 收口 + v24+ 窗口显示至 11:30）；本轮 v24.0 为其中第一段（02:50–03:1x）；计划 [自主长程计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)；记录 [自主推进 v24.0](PENTAX-K3II-自主推进-v24.0-2026-12-19.md)。
> 入口：[当前入口 v24.0](PENTAX-K3II-当前入口-v24.0-2026-12-19.md)；报告 `_analysis/m84_m86_window_display.md`；基线：v23 clean-clone 报告 `21776c3`（代码/测试 `aeb9b14`；554 tests）。

## 0. 一句话

在 v23 主窗之上，用**纯逻辑 WindowLayout + Tk 面板管理**建成 GFX 式**独立窗口显示**基础：`浮动屏幕/EVF 镜像窗`（1×/2× 整数最近邻、Pin 置顶、抓一帧、隐藏可重开、跟帧）与 `机身窗`（三面矢量机体 dark/studio + 屏/EVF/肩屏宿主镜像 + 点击只映射 3 个已证实键）；主窗工具栏 + `--float-monitor` / `--body-window`；`WindowLayout` 预置 float/body/controls 三面板（controls 控制窗 v25 再做）。全部是**宿主 Tk 窗口/宿主镜像/矢量示意**（非固件像素/非真取景/非贴图，三面非六面），不含图像后处理/光学/音频/主题包；未改引擎/固件/镜像/检查点。测试 **554→572**（+18）；全量 **572 passed, 0 skipped**。

## 1. 交付（M84–M86）

### 1.1 M84 窗口管理公共层
- `k3ii/ui/window_layout.py`（新，纯 Python，无 Tk）：`WINDOW_ORDER=('float','body','controls')`、`WINDOW_LABELS`、`WINDOW_BASE_SIZES`、`SCALES=(1,2)`；`WindowLayout`（open/close/toggle/pin/scale/open_ids/rows/snapshot）；`arrange_positions(anchor, sizes, screen, gap=12, margin=8)`：右列（上移 clamp）→左列→下方一排（上移若压主窗则拒绝）→小屏兜底；`overlapping_pairs`；`panel_base_size`。
- `k3ii/ui/app.py`：`window_layout=WindowLayout()`、`_panels`、`_panel_buttons`、`_last_capture`、`_arrange_job`；`root.bind('<Configure>', _on_root_configure)` 160ms 防抖 → `arrange_panels`；`open_panel/close_panel/toggle_panel`；`_ensure_panel` 延迟创建 float/body；`_update_panels_capture`（在 `_on_capture` 存 `{path,caption,size}` 后推给面板）；`_update_panels_state`（`_on_state`/`_fire_shutter` 推给机身窗肩屏）；`_destroy_panels`（`TkApp.close` 开头销毁全部 Toplevel）；工具栏在 realscreen 加 `浮动屏幕`/`机身窗` 按钮（其它模式不变）。
- 主窗尺寸实测：v23 800→（+浮动按钮）865→（+机身按钮）918 宽 ×1199 高；位置由 Windows 决定；三窗排布不重叠（见 §2）。

### 1.2 M85 浮动屏幕/EVF 镜像窗（`k3ii/ui/panels.py` `FloatMonitorPanel` + `float_caption`）
- 独立 Toplevel `PENTAX K-3 II · 浮动屏幕（宿主镜像）`；顶栏 `置顶 Pin：关/开`（`top.attributes('-topmost', bool)`，状态入 WindowLayout，重开保留）、`缩放：1×/2×`（`tk.PhotoImage.zoom(2,2)` 整数最近邻，无插值/无新细节；画布 480×320↔960×640；切换后 `app.arrange_panels()` 重排）、`抓一帧`（`app.capture(clean=False)`）、旁注 `独立窗 · 宿主镜像（非固件）`；底部 `float_caption(原 caption, scale)` = 原 caption + ` · 浮动镜像 N×（宿主绘制近似放大，非固件像素/非真取景）`。
- `update_frame(path,caption,size)` 缓存最近帧（未建窗/隐藏也缓存；show 立即显示）；`WM_DELETE_WINDOW`→`app.close_panel('float')`（隐藏可重开）；`hide` withdraw；`destroy` 清引用。
- 跟随：主窗 `_on_capture`→`_update_panels_capture`→`update_frame`；换页/调参/模式/拨轮/恢复都触发抓帧；浮动窗自动更新。隐藏时缓存不丢。
- 隐藏 Tk smoke：`v24_float_smoke.py`（`pin_btn.invoke()`→topmost=1；`scale_btn.invoke()`→2×/960×640→回1×/480×320；toggle 关/开；destroy）。

### 1.3 M86 机身窗（`panels.BodyPanel` + `body_window_caption`）
- 独立 Toplevel `PENTAX K-3 II · 机身窗（宿主示意 · 三面）`；`BodyPanel` 复用 `body.compose_parts((0,0,640,210))`（49 图元；正/背/顶三面）+ `body_canvas.draw_body`；主题 `dark`/`studio`（`body.theme_names()` 顺序；顶栏 `主题：…（点此切换）`，主题 token canvas 色同步；镜像保留）。
- 镜像：`back.lcd`（背屏）与 `back.eyecup`（EVF）按 rect 用 `PhotoImage.subsample(k=subsample_factor(...))` 居中贴入（不插值），来源主窗当前抓帧；`top.lcd` 肩屏用 `panel.shoulder_lines(state, max_lines=2|3, shot)` + `shoulder_layout` 画 `T/F/K` 或 `S` 行（与主窗同源状态；`app._update_panels_state` 在状态轮询/快门时推）。
- 点击：`hit_parts(self._parts,x,y)`→`pressed_parts` 130ms 按压反馈（`draw_body` 后 `_raise_overlays` 把镜像/肩屏抬回上方）→`keymap.key_for_body_part`：`back.menu→KEY90`、`back.af→AF`、`front.release→S1`（前两者映射后调 `app._press_key(key)`；`front.release`/`top.shutter` 置 `_pending_shutter=True`）；`back.play` 等未映射只提示 `describe`；空白提示。
- 顶栏 `抓一帧`（`app.capture(clean=False)`）；关闭=隐藏可重开；`_on_root_configure`/`arrange_panels` 跟随重排。
- 隐藏 Tk smoke：`v24_body_smoke.py`（49 图元、mirrors 2、肩屏 T/S 行、点击 4 部位结果、`theme_btn.invoke()` dark→studio 后镜像仍在、关/重开、destroy）。

## 2. 最终验证

| 项 | 结果 | 证据 |
|---|---|---|
| 全量 gate（572） | **572 passed, 0 skipped, 1 warning in 386.54 s**（pytest 387.2 / verify_all 21.8 / verify_lv 11.6 / consistency 0.7）；四项 **421.3 s**；**AV 148**；exit 0 | `_analysis/m84_gate_full_572.txt` |
| 新增单测 | `test_ui_window_layout.py` 9 + `test_ui_panels.py` 9 = 18；全部通过 | 本轮实测 |
| focused | realscreen 31 + hostparams 8 + hostdials 10 + window_layout 9 + panels 9 + matrix_keys 10 + keylabels 5 = **82 passed**（exit 0） | 本轮实测 |
| 无字体子集 | hostparams/hostdials/window_layout/panels = **36 passed**（exit 0） | 本轮实测 |
| collect / 源 def | **572** / **558**（v23 554/540 + 18） | `pytest --collect-only`；脚本 |
| 隐藏 Tk smoke | float、body 均通过（真实 Tk 按钮 `.invoke()`；详见 §1） | `_analysis/refs/v24_float_smoke.py`、`v24_body_smoke.py`（ignored） |
| 真实三窗 CUA | 03:02–03:03：main 918×1199 @(59,52) → right 977；float 515×440 @(995,83)（gap18，bottom523）；body 658×312 @(995,543)（gap20）；三窗皆在屏且不重叠 | CUA `getWindows()`/`getScreenshot()` |
| 截图 | `docs/images/k3ii-v24-main-with-float.png`（`DEB26832…9FF6`）、`k3ii-v24-float-monitor.png`（`EEB5C780…3B47`）、`k3ii-v24-body-window.png`（`7954613A…C438`） | CUA 窗口截图 |
| verify_evening | **exit 0 / 全部通过**（9 段 16 项 OK；最终 03:15:55 本机） | `_analysis/m84_verify_evening.txt` |
| selfcheck / demo | `--selfcheck` **exit 0、自检结果全部通过**（4 源 OK）；`run_demo.py --fast` **exit 0** | `_analysis/m84_selfcheck.txt`、`m84_demo_fast.txt` |
| 文档门禁 | doc audit **162/162/0**；consistency 一致（入口/README=572；CFG 572/558） | 本轮实测 |
| clean-clone | HEAD `2872bac`：**3918 = tracked 3916 + 2**；collect **572**；selfcheck 全部通过（exit 0，3.3 s）；focused **82 passed**（exit 0，5.7 s）；`--fast` **40.0 s** 四项 OK（pytest SKIP，39.9 s）；demo `--fast` exit 0；副本在 `F:\gfx100s-emulator\_audit_cleanclone_v24_final` | `_analysis/m84_clean_clone_v24_final.md` |

## 3. 诚实边界 / 未做

1. **宿主 Tk 窗口**：浮动窗/机身窗是宿主显示功能；镜像/机身/肩屏全是宿主 PIL 矢量示意/占位（2× 只是整数像素放大），**不是固件像素、不是实时取景/实拍、不是贴图**；不写检查点/镜像/引擎。
2. **只借窗口显示架构**：三面（非 GFX 六面）、无主题包/多语言/音频/光学/RAW/JPEG 后处理；`controls` 控制窗仅在 WindowLayout 预留（`open_panel('controls')` 尚未实现，v25 做）。
3. **点击机身窗只映射 3 键**：back.menu→KEY90、back.af→AF、front.release→S1；`back.play` 等未映射不猜；不验证固件按键采样/消费（已结案边界）。
4. **真实输入**：本段真窗口证据为 CUA 只读截图/窗口清单；按钮用隐藏 Tk `.invoke()` 验证；未发送自动系统鼠标（外部真实输入证据见 v23 m80）。无 Tk 布局自动像素测试；+12×40 外框余量经实测但不同 DPI/主题未穷举。
5. **未跑 soak**（未改引擎/镜像；v21 e67 3/3 仍引擎证据；AV 148 已知基线）。v23 既有 554 tests 全部保留通过（572 全量）。

## 4. 文件地图

- 入口/计划/记录/收口：`docs/PENTAX-K3II-当前入口-v24.0-2026-12-19.md`、`docs/PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md`、`docs/PENTAX-K3II-自主推进-v24.0-2026-12-19.md`、本文件。
- 报告：`_analysis/m84_m86_window_display.md`、`m84_gate_full_572.txt`、`m84_verify_evening.txt`、`m84_selfcheck.txt`、`m84_demo_fast.txt`、`m84_clean_clone_v24_final.md`。
- 代码：`k3ii/ui/window_layout.py`（新）、`k3ii/ui/panels.py`（新）、`k3ii/ui/app.py`、`run_ui.py`；测试 `tests/test_ui_window_layout.py`（新）、`tests/test_ui_panels.py`（新）。
- 截图：`docs/images/k3ii-v24-main-with-float.png`、`k3ii-v24-float-monitor.png`、`k3ii-v24-body-window.png`。
- 下一段 v25.0（控制窗/快捷键/模式拨盘等）见推进记录；WIP 不混入 v24 提交。
