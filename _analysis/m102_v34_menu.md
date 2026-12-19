# m102 · v34.0：realscreen MENU 按键修复（宿主演示菜单 P1）

> 日期：2026-12-19 下午（13:47–14:xx，Asia/Shanghai）；触发：用户测试后报告「menu 按键仍然无法正常工作」，要求分析/设计计划后「按照方案进行持续自主推进」。
> 基线：HEAD `3d26ef1`（v33 收口）→ 本提交；620→**631 tests**。

## 0. 问题 / 根因

- 用户在 `--realscreen` 主窗点 `MENU` 无可见效果：`_press_key('KEY90')` → `_on_direct_without_fold` → `RealStatusSource.handle_key('KEY90')`；旧代码仅在 Playback 子处理及 PLAY/LIVE/KEY8F/4WL/4WR/4WOK 有分支，**没有 KEY90 分支**，status/panel/select/liveview/pb_std 全返回 `False`（复现于分析；旧测试多处锁定）。
- 旧 `REALSCREEN_KEY_LEGEND` 写明「MENU 仅固件键；示意页无页面动作」；`--camera/--fwmenu` 的 `FirmwareMenuSource` 才有 4WU/4WD/4WOK/MENU 演示菜单（根页 MENU 仍无上级）。
- `REALSCREEN_KEY_ORDER` 仅 11 键，**没有 4WU/4WD**；即使加菜单也没有上下选择键。

## 1. P1 实现（按批准方案）

### 1.1 新 `k3ii/ui/hostmenu.py`（纯状态，无 Tk/PIL/固件）
- `ROOT_ITEMS`：手册 印刷 p.19（PDF p.21）顶部截图可见 6 项示例——Memory Card Options / Image Capture Settings（submenu=image_capture）/ AF Assist Light / Digital Filter / HDR Capture / Pixel Shift Resolution。
- `SUBMENU_ITEMS`：Image Capture Settings 的 4 项——File Format（host_key=format）/ JPEG Recorded Pixels（jpeg_pixels）/ JPEG Quality（jpeg_quality）/ RAW File Format（值 PEF，示例、不接 HostParams）。
- `HostMenuModel`：root↔image_capture 两层、选中循环、notice、`move/enter/back/adjust`；`enter` 在非子页行返回 notice（不假进子页），在子页确认回 root；`back` 子页回 root / root 返回 `exit`；`adjust` 仅子页改 HostParams，RAW 行返回提示。
- 值表 `root_values(host_params)`（capture=format+jpeg_pixels、hdr=filter，其余示例；无 hp 默认）与 `submenu_values(host_params)`（三项 HostParams + PEF）。

### 1.2 `realscreen.py` 宿主 Menu 页
- `CAPTION_MENU`（明确：宿主演示菜单、手册 印刷 p.19/PDF p.21 近似、非固件像素/非真机菜单树、P1 仅 Image Capture Settings 接宿主参数）；`CAPTIONS['menu']`、`SOURCES['menu']`。
- `render_menu(layer, root_selected, sub_selected, root_values, sub_values, notice, width, height)`：480×320 宿主 PIL，顶部 5 类小图标 + 1–4 页签（1 高亮）+ Rec. Mode 标注；root 6 行（选中反显；Image Capture Settings 带 ▶ 与组合值）；子菜单 4 行（值列）；提示行；底部软键（root：MENU Exit；子菜单：MENU Cancel + 4WOK OK）；两行脚注（manual print p.19 / PDF p.21 近似、示例项、非固件像素/真机菜单树）。全部 ASCII，PIL 字体回退不溢出。
- `RealStatusSource`：新增 `_before_menu`、`_menu=HostMenuModel()`；`_render('menu')` 与 `info`（`menu_layer/root_selected/sub_selected/root_item/sub_item/notice/menu_kind='host_demo_menu'/menu_scope/root_values/submenu_values`）；`_handle_menu_key`；`handle_key` 在非 Playback 页收到 KEY90 → 记住原页进入 menu；exit 还原原页且对 panel 还原对应 `PANEL_CAPTIONS[panel_variant]`（修掉初版退出 panel C 时回到 A caption 的 bug）；Playback 内 KEY90 P1 保持 no-op。
- `key_help_text`：菜单 root/子菜单专用 title/context（4WU/4WD/4WOK/4WL/4WR/MENU 语义）；status/panel×3/select/liveview context 加 `MENU → 宿主演示菜单`；图例更新：MENU 进/出菜单（不再写无页面动作）、4WU/4WD 选条目/子项、4WOK/4WL/4WR 菜单语义。

### 1.3 按键条（13 键 7+6）
- `keylabels.REALSCREEN_KEY_ORDER = KEY_ORDER + ('LIVE','PLAY','4WU','4WD','4WL','4WR','4WOK')`（13 键）；MATRIX_LABELS/KEY_HELP 已有 4WU/4WD 标签，补充说明。
- `app._draw_keys`：`len(order)>12` 时 `cols=7` → 第一行 7 键（AF,S1,S2,DISP,MENU,KEY91,LIVE），第二行 6 键（PLAY,4WU上,4WD下,4WL左,4WR右,4WOK）；`key_box=(640,132)` 仍两行，主窗高度不因按键条增加。
- `TkApp._on_direct_without_fold`：先调用 screen.handle_key 再按结果 set_status；MENU 被接住时显示「按键 KEY90：宿主界面动作（无已验证固件折叠快路径，不写固件状态）」并 capture；未接住仍显示原「本页无界面动作」提示。
- `run_ui.py` realscreen 模式文案更新（MENU 进/出宿主菜单、13 键/子菜单等）；`pytest` 中 `grid_rects(13,...,columns=7)`、`REALSCREEN_KEY_ORDER`/len 断言更新。

## 2. 交互口径（P1，诚实边界内）

| 位置/键 | 结果 |
|---|---|
| status/panel/select/liveview 按 MENU（或机身窗 back.menu） | 进入 menu root；原页/panel 变体/Live View 状态保留；caption=CAPTION_MENU |
| root 4WU/4WD | 6 项循环选中（反显）；4WD 到 Image Capture Settings；清 notice |
| root 4WOK（Image Capture Settings） | 进入 image_capture 子菜单； |
| root 4WOK（其它 5 行） | 保持 root，notice=`host demo (P1): this row is an example only; no subpage`（重画提示） |
| root 4WL/4WR | P1 不切页签（False，不动作；留 P2） |
| 子菜单 4WU/4WD | 4 项循环 |
| 子菜单 4WL/4WR | HostParams.step 对应 format/jpeg_pixels/jpeg_quality（-1/+1，不环绕，端点返回不变+notice 显示当前值）；RAW File Format 仅提示 example-only |
| 子菜单 4WOK | 确认 → 回 root + notice `confirmed (host demo): …`；改动已即时生效 |
| 菜单内 MENU（子菜单） | 取消 → root（清 notice） |
| root MENU | 退出回 `_before_menu` 原页；panel 保持原变体与对应 caption；Live View/selection 按原页 |
| 菜单页 DISP/LIVE/PLAY/AF/S1/S2/KEY91 | 一律不动作（False） |
| Playback 页 MENU | P1 不动作（False） |

## 3. 证据

- 隐藏 Tk 点击路径 smoke `_analysis/refs/v34_menu_click_smoke.py`（真实 TkApp，hidden root）：13 键 rect 13 个 → 两行 y=6/69（各 7/6），全部在 640×132 内；`_on_key_click` 计算 MENU/4WD/4WOK/4WR/4WL 矩形中心逐一触发：page status→menu→4WD root_index=1→4WOK layer=image_capture→4WD+4WR jpeg_pixels 24M→14M（notice `JPEG Recorded Pixels: 14M`）→4WL 24M→4WOK layer root `confirmed (host demo): JPEG Recorded Pixels`→MENU exit status；status 文本显示「按键 KEY90：宿主界面动作…」；全部通过。
- 可见 Tk 事件绑定补充（`_analysis/refs/v34_menu_event_visible.py`，真实映射窗口 3s 自动关闭；Tk `event_generate('<Button-1>')` 发到 mapped key_canvas，非 `_on_key_click` 直调、非系统鼠标）：`start status → MENU: menu → 4WD/4WOK: image_capture root_index=1 → 4WD/4WR: 14M notice JPEG Recorded Pixels: 14M → 4WOK+KEY90: status 14M`；绑定路径通过。
- 真实可见窗口截图（CUA 只读截图；`run_ui.py --realscreen --auto --float-monitor --body-window --controls-window`）：13 键 7+6 两行，主窗 1036×1308、float 515×440@(1083,10)、body 790×312@(1083,458)、controls 587×658@(1083,778)，无叠（主窗高度 1240→1308 来自更长的按键说明，2560×1440 内）。`docs/images/k3ii-v34-realscreen-13keys-status.png`（`AC9EEC97E4C158F0DF2C5CB88F9513F2951494724A122BE3C3ACF27AE30B97D8`）。
- 可见 TkApp 菜单画面（`_analysis/refs/v34_menu_visual_demo.py` 用真实 TkApp+RealStatusSource 自动按 MENU/导航供截图；**不是系统鼠标点击**）：`docs/images/k3ii-v34-menu-root.png`（`6178AB5C53E49301A189F532A503C25C3BB99BF8251B7AE4C1B323D64259D99B`）、`docs/images/k3ii-v34-menu-submenu.png`（`B2D0B486104E8FE2EC837614E77C97EFD268876FD2C1512AF9B44D83ECA0B18F`；JPEG Recorded Pixels 14M、notice 同步）。
- CUA 实际系统点击尝试返回 timeout（未重放；未把该次输入当作证据）；真实鼠标/键盘输入证据仍只在早先 m51/v23 外部记录；本次按钮路径以隐藏 Tk `_on_key_click` 实测 + 用户实测为准。

## 4. 测试 / 证据数字

- 新 `tests/test_ui_hostmenu.py` 5：catalog ASCII/6+4/映射；值表跟 HostParams；循环/清 notice；enter/confirm/back；三 HostParams step + RAW 示例。
- 新 `tests/test_ui_realscreen_menu.py` 6：render 尺寸/层/选中/值/notice 像素差异+ValueError；四页进入退出/原 panel C caption 恢复/Playback 不接；root 导航/非子页提示/其他键忽略；子菜单改值/确认/取消/保留 HostParams；帮助/图例；PNG 写盘与 info 回读。
- 更新：`tests/test_ui_realscreen.py`（移除 KEY90 no-op / 13 键/columns=7 / hostmenu 纯 import 白名单）；`test_ui_matrix_keys.py`（order 13）；`test_ui_hostparams.py`（help keys 含 4WU/4WD/MENU）；既有批次全过。
- collect **631**（620+11）；源 def **617**（606+11）；focused **141 passed**；无字体 **136 passed, 5 skipped**（以实际门禁为准）。
## 6. 全量验证（提交前）

- **631 passed, 0 skipped, 1 warning in 387.51 s**（pytest 388.4 / verify_all 22.6 / verify_lv 11.3 / consistency 0.8）；四项 **423.1 s**；AV 148；wrapper **exit 0**（14:13:32–14:20:35）→ `_analysis/m103_gate_full_631.txt`。
- collect 631 / 源 def 617；focused **141 passed**；无字体 **136 passed, 5 skipped**；doc audit 162/162/0；consistency 一致。
- verify_evening/selfcheck/demo/clean-clone 见 `PENTAX-K3II-收口-v34.0-2026-12-19.md` 与推进记录。


## 5. 诚实边界 / 未做（P2）

- 菜单是**宿主演示菜单**：条目/排布来自手册 印刷 p.19 / PDF p.21 顶部画面的近似；**不是完整菜单表（PDF p.22–28 未逐项录）、不是真机菜单树、不是固件像素；动作映射是宿主演示**。
- P1 只做 Rec. Mode 页签 1 + Image Capture Settings 子菜单；其它 5 行仅展示 + no-subpage 提示；4WL/4WR 根页不切页签；页签 2–4 与五类菜单留 P2。
- 子菜单只接 `format / jpeg_pixels / jpeg_quality` 三个 HostParams；RAW File Format 只是 PEF 示例（不改值）；值是宿主示意非相机设置；不写固件/镜像/检查点/引擎。
- Playback 内 MENU 暂不动作；`--camera/--fwmenu` 原固件字库菜单路径与根页 MENU no-op 语义未改（m46 仍为独立演示）。
- 按键条 11→13 使主窗帮助文案增高 68px（1240→1308）；2560×1440 内四窗无叠；更小屏沿用自适应兜底未穷举。
- 首次 CUA 系统输入点击超时，未声称真实鼠标点击；用户桌面实测为准。无 soak 新增长稳。

## 7. reviewer-v30 独立复核（14:25–14:32）与收尾修（14:32–14:35）

- **结论：通过，无 Blocker/Major；1 Minor + 2 Nit**（`m103_review_v34.md`）。独立 BFS 20 万状态/1,424,696 转移：caption 一致性/进菜单 `_before_menu==原 page`/退出还原 0 违反（restored=26,115）；v34 五个相关测试文件 62 passed；631 collect 复核。
- 已修 Minor：`run_ui.py` docstring 与 `--realscreen` argparse help 更新为 v34 13 键 7+6 + MENU 宿主菜单描述（`--help` 与 README/运行文案一致）。
- 已修 Nit：`_on_direct_without_fold` 异常改显示『按键 X：宿主界面动作异常（…）』；BFS attrs 加入 `_before_menu` 及 menu layer/index（非 menu 页折叠为 None；notice 仍由 menu 专门测试覆盖）；另补可见 Tk `event_generate` 绑定 smoke（非系统鼠标）：`start status → event MENU: menu → 4WD/4WOK: image_capture root_index=1 → 4WD/4WR: 14M notice → 4WOK+KEY90: status 14M`。
- 复核后最终 gate 结果（HEAD 043bf18）：**631 passed / 366.50 s**（pytest 367.3 / verify_all 20.1 / verify_lv 10.7 / consistency 0.8；四项 398.9 s；AV 148；exit 0 elapsed 399.1 s）→ `m103_gate_final_631.txt`；verify_evening/selfcheck/demo 14:46:01/04/18 exit0（`m103_*_final.txt`）。reviewer-v30 收尾复核通过（无遗留）。
