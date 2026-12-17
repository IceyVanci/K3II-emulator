# m60：Playback 组（v19.0 第 2 片）—— 11 键条 + PLAY 入口 + 5 项 selection 浮层 + Histogram（Brightness/RGB）+ Standard/None + Detailed stub（2026-12-17 19:04–19:1x 本机）

> 设计来源：`_analysis/m59_playback_design.md`（playback-designer，只读 18:38–19:04；165 行；报告 §2 坐标 / §3 入口 / §4 切片 / §5 字段原文）。
> 基线：HEAD `3c73e69`（m59 后）/ 519 tests / clean。回放照片无来源 → **全部是占位**；数值为手册示例；非固件像素、非真机截图。

## 0. 一句话

路线 A 从「四屏」扩为「四屏 + **Playback 组**」：`--realscreen` 键条改为 **11 键 2 行** = 6 直读 + `LIVE` + **`PLAY`（宿主演示键，非真机 Playback(3)）** + `4WL`/`4WR`/`4WOK`；`PLAY` 进入 `pb_std`，再按回原页；Playback 内 `KEY8F` 开/关 **Playback Info Display selection**（5 模式原文、标题=当前高亮项、5 图标横排、浮层底为压暗的 Standard），`4WL/4WR` 移高亮、`4WOK` 确认；非浮层 `4WL/4WR` 在 Histogram 页切 **Brightness ↔ RGB**。实现 `render_pb_standard` / `render_pb_none` / `render_pb_detail_stub` / `render_pb_select` / `render_pb_hist(kind)`。测试 519→**525**（realscreen 20 条）。**m60 不含 Detailed 真页**：stub 如实写 `detail_implemented=False, fields_total=50`，Still 46 项 → m61、Movies 28 项 → m62。

## 1. 设计要点（m59_playback_design.md）

- **50 字段不是一屏**：手册「Detailed Information Display」50 字段是 Still 第 1 页 1–38（38）+ 同屏 Page 2 的 43–50（8）+ Movies 28（含 39–42）的**并集**；单屏最多 38。m61 做 Still 两页=46 项；m62 Movies 补齐 39–42 / 并集 50。
- **5 模式原文**（txt 1099–1123）：Standard Information Display / Detailed Information Display / Histogram Display / RGB Histogram Display / No Information Display。
- **selection 浮层**：底仍是 Standard 回放画面（压暗）；居中深灰盒白边；标题=当前高亮模式名（随 4WL/4WR 变）；5 个图标横排（无逐项文字标签；第 1 个高亮）。C/D 选、E 确认 → 用 4WL/4WR/4WOK 的宿主演示。
- **Histogram 14 字段原文**（txt 1457–1486）：`PB_HIST_ITEMS`；Brightness 满屏照片+中下深底山形直方图+底条；RGB=左照片+亮度直方图、右 R/G/B 三面板；手册为灰度 → R/G/B 颜色是**宿主提示**；直方图是**示意柱**（非测量）。
- **入口**：真机是 Playback 键(3)（不在我们 6 直读/矩阵固件名中）→ 新 `PLAY` 为**宿主演示键**；不进 MATRIX_LABELS/DIRECT_KEY_MODES → 走 app `_on_direct_without_fold`（不碰固件状态，同 m49 DISP 路径），只做界面动作。4WL/4WR/4WOK 是 m46 已有固件矩阵键（真实 tap_matrix 采样）。

## 2. 代码改动

### 2.1 常量（`k3ii/ui/realscreen.py`）
- `PB_DISPLAY_MODES`（5 原文）、`PB_MODE_PAGES = ("pb_std","pb_detail_stub","pb_hist","pb_hist_rgb","pb_none")`（下标与模式一一对应）、`PB_HIST_ITEMS`（14 原文）、`PB_STD_EXAMPLE`/`PB_HIST_EXAMPLE`（手册示例值：1、100-0001、AEL、RAW、1/2000、F2.8、ISO 200、+0.3、JPEG、RGB、AEL RAW）。
- 新 caption 常量：`CAPTION_PB_STD`（印刷 p.14/PDF p.16）、`CAPTION_PB_SELECT`（同页）、`CAPTION_PB_NONE`（同页）、`CAPTION_PB_DETAIL_STUB`（印刷 p.14–15/PDF p.16–17，明写 m60 stub/m61/m62）、`CAPTION_PB_HIST`（印刷 p.15/PDF p.17）；均含 宿主绘制/占位/非固件像素。

### 2.2 渲染（全部 PIL；480×320）
| 函数 | 内容 |
|---|---|
| `_photo_placeholder(d, box)` | 回放**占位**：深蓝渐变条带+斜光带+「PLAYBACK IMAGE / placeholder (host drawn · no captured image)」；无任何照片来源 |
| `render_pb_standard()` | 满屏占位 + 右上 `1` `100-0001` + `AEL`/`RAW` 小徽标 + 底条 `JPEG 1/2000 F2.8 ISO 200 ⚡+0.3` |
| `render_pb_none()` | 仅满屏占位（+底部小字说明） |
| `render_pb_detail_stub()` | 明确 stub 页：标题 Detailed Information Display + 占位小图 + 「m60 STUB · not implemented yet (m61=Still p1+Page2; m62=Movies)」+ 并集说明 + `fields_total=50` |
| `render_pb_select(selected=0)` | 压暗 Standard 底 + 圆角盒 `(36,92)-(444,218)` 白边 2px + 标题（模式名 18px）+ 5 图标槽 56×44（x=64,138,212,286,360,y=128..172；选中白边 3px/更亮）+ 底部提示 `LEFT / RIGHT: select · OK: confirm (host demo)`；`selected` 取模 |
| `render_pb_hist(kind="bright"|"rgb")` | Brightness：满屏占位 + 顶带（AEL RAW、RGB+▲▼、锁、卡槽1、100-0001）+ 直方图面板 `(96,136)-(402,266)` 22 柱示意（10..88px）+ 底条；RGB：顶带 + 底条 + 左照片 `(8,38)-(232,144)` + 亮度直方图 `(8,150)-(232,266)` + 右 R/G/B 三面板 `(240,38)-(472,108)/(240,114)-(472,184)/(240,190)-(472,266)`，柱色淡红/绿/蓝（**宿主提示**），角标 R/G/B |
| `_pb_footer(d, text)` | 6px 底部小字；**过长自动缩到 5/4px**（≤474px），避免 RGB 长脚注被裁（首版发现并修） |

### 2.3 状态机（`RealStatusSource`）
- 新属性：`PB_PAGES`、`CAPTIONS` 9 键（4 基础 + pb_std/pb_select/pb_detail_stub/pb_hist/pb_hist_rgb/pb_none 实为 10 键）、`SOURCES` 10 键；`_before_playback`、`_pb_mode`、`_pb_sel`。
- `handle_key` 顺序：① `PLAY`：在 Playback（page 以 `pb_` 开头）→ 回 `_before_playback`；否则记 `_before_playback=page`、重置 `_pb_mode="pb_std"`/`_pb_sel=0` → `page="pb_std"`。② 在 Playback → `_handle_playback_key`。③ 非 Playback 按原逻辑：`LIVE` 进出 liveview；`KEY8F` 三态循环；liveview 页 KEY8F 不动作。
- `_handle_playback_key`：`KEY8F` → 开浮层（`_pb_sel=当前模式下标`）或取消（回 `_pb_mode`）；浮层内 `4WL/4WR` 高亮 -1/+1 取模 5、`4WOK` → `_pb_mode=PB_MODE_PAGES[_pb_sel]`、`page=_pb_mode`；非浮层 `4WL/4WR` 在 `pb_hist↔pb_hist_rgb` 切换并同步 `_pb_mode`；其余 False（含 `LIVE`）。
- `_render`：新增 6 个 pb 分支；`info` 新增 `playback_image_placeholder=True`（所有 pb 页）；`pb_select` → `options=list(PB_DISPLAY_MODES), selected, select_implemented=True`（**仅宿主演示**）；`pb_hist/pb_hist_rgb` → `fields=14, hist_kind`；`pb_detail_stub` → `detail_implemented=False, fields_total=50, note`；其余不变。
- `_demo` 增存 6 张 pb PNG。

### 2.4 键条 / run_ui
- `k3ii/ui/keylabels.py`：`REALSCREEN_KEY_ORDER = KEY_ORDER + ("LIVE","PLAY","4WL","4WR","4WOK")`（11 键）；`PLAY` **不进** `MATRIX_LABELS`/`KEY_LABELS`（app 标签 fallback 显示 `PLAY`）；`MATRIX_KEYS` 未改。
- app `_draw_keys`：`cols=min(11,6)=6` → grid 2 行（第 1 行 6 直读；第 2 行 LIVE, PLAY, 4WL 左, 4WR 右, 4WOK；第 6 格空）；`--camera/--fwmenu` 的 11 键 FWMENU 不变。
- `run_ui.py`：`--realscreen` help/usage/mode 更新（四屏 + Playback 组；印刷 p.10/12/13/11/14/15 ↔ PDF p.12/14/15/13/16/17；PLAY 宿主演示键；回放画面占位）。

## 3. 测试（519 → 525）

- 更新：`test_run_ui_wires_real_key_order_for_realscreen`（11 键、PLAY not in MATRIX_LABELS/KEY_LABELS、4WL/4WR/4WOK 在 MATRIX_LABELS、`grid_rects(11,…,cols6)` 2 行越界检查、run_ui 含 Playback/PLAY）；`test_ui_matrix_keys.py::test_keylabels_matrix_labels_keep_firmware_names` 同步 11 键 + PLAY。
- 新增 6 条（`tests/test_ui_realscreen.py`）：
  1. `test_playback_mode_and_hist_items_are_manual_text`（5 模式 / 14 字段原文 golden）；
  2. `test_play_enters_playback_and_returns_to_origin`（4 个入口回原页；Playback 内 LIVE/KEY90 忽略；liveview 页 KEY8F 仍不动作）；
  3. `test_playback_selection_overlay_navigation_and_confirm`（5 项循环、确认到 pb_none/pb_hist/pb_hist_rgb/pb_std/pb_detail_stub；DISP 取消回 `_pb_mode`；非浮层 4WOK no-op）；
  4. `test_playback_hist_brightness_rgb_toggle`（Brightness↔RGB 宿主切换、stub 页 4WL/4WR no-op）；
  5. `test_playback_renders_are_480x320_and_distinct`（7 渲染 480×320 RGB、确定性、sel0≠sel2、bright≠rgb、std≠none、std≠stub、selected 取模 99→4）；
  6. `test_playback_captions_sources_and_info`（逐页 caption 双标 + 宿主绘制/占位/非固件像素；info options/selected/fields/hist_kind/detail_implemented/fields_total/playback_image_placeholder）。
- 实测：`pytest tests/test_ui_realscreen.py tests/test_ui_matrix_keys.py tests/test_ui_keylabels.py -q -o addopts=` → **35 passed**（20+10+5；2.21 s）；`--collect-only` → **525**（519+6）。

## 4. 图片（docs/images；由 `_analysis/m60_refresh_playback_previews.py` 生成）

- 新增：`k3ii-realscreen-pb-select.png` `9b62343de719`（16,605 B）、`-pb-hist.png` `051110fed42b`（10,728 B）、`-pb-hist-rgb.png` `d886b4ae634d`（11,427 B）、`-pb-standard.png` `77141e4fd550`（15,558 B）、`-pb-none.png` `556bde01195f`（11,369 B）、`-pb-detail-stub.png` `d1dce70634b6`（15,187 B）、合图 `k3ii-realscreen-playback.png` `1a733a04eda0`（1472×734，3×2 + 标题 + 脚注）。
- 重生成真窗口截图 `k3ii-realscreen-window.png`：**9847f01570b0**（32,362 B；798×540；Status 页 + **11 键 2 行**：AF/S1/S2/DISP/MENU/KEY91 + LIVE/PLAY/4WL 左/4WR 右/4WOK）——m55 的 7 键截图被替换（历史见 git）。
- 其它不变：status `efca484d9370`、select `714bd8c72b58`、panel `1b3f115698f8`、liveview `c17401466729`、four `15e94501457e`。

## 5. 门禁（m60 后）

- 19:13:1x `sandbox_gate.py --fast` → **四项全通过 32.2 s**（verify_all 20.5 s / verify_lv 10.9 s / consistency 0.7 s）；consistency 一致（入口/README 525；源文件 def 511）；`m41_doc_audit` 162/162/0；collect **525**。
- **全量 525（m60 后）**：19:14:12→**19:20:40**，**524 passed, 1 skipped, 1 warning in 367.32 s**；verify_all 20.1 s、verify_lv 10.9 s、consistency 0.7 s → **四项全通过 399.7 s**（日志 `m60_gate_full_525_1914.txt`；`m60_final_gate.md`）。

## 6. 诚实边界

- **回放照片无来源 → 所有 Playback 画面是占位**（`PLAYBACK IMAGE · placeholder (host drawn · no captured image)`）：不是手册照片、不是已拍图像、不是相机输入；hero 图/直方图柱是示意（非测量，非真直方图数据）。
- `PLAY` 是**宿主演示键**（不是真机 Playback(3) 键，非矩阵/直读固件键）；`4WL/4WR/4WOK` 的 ◀/▶/OK 语义是宿主演示（其物理方向语义 m46 已标为推断；走真实矩阵采样）；Playback 内的 `DISP/KEY8F`=开/关 selection 浮层 是宿主演示手册 INFO(G)（DISP↔INFO 未证实）。
- selection 的 C/D 选、E 确认用 4WL/4WR/4WOK 模拟（`select_implemented=True` 仅指宿主演示可用；**不是**真机按键或固件行为）；浮层位置/图标均为近似（图标为自绘示意，不是手册像素）。
- **Detailed 在 m60 只是 stub**（不画任何字段；`detail_implemented=False, fields_total=50`）；50 字段原文/并集结构见设计报告 §5，m60 不声称实现。Standard/None/Histogram 的字段数与标签：Standard/None 手册无编号字段表（按页图元素近似）；Histogram 14 字段原文 golden，但画面只画数字/图标/柱示意，不逐项印字段名。
- 手册 ▲▼ 切换 Histogram 是读图/文本框推断；RGB 颜色是宿主提示（手册灰度）；`1/2000 F2.8 ISO 200 +0.3 JPEG 100-0001` 等均为手册示例值，不是机内读数。
- 非固件像素、非真机截图；不改变任何固件/基线/镜像；只做路线 A 宿主渲染 + 状态机。

## 7. 下一步（v19.0）

- **m61**：Detailed Information Display（Still 第 1 页 1–38 + Page 2 43–50 → 46 项；`render_pb_detail(part=1|2)`；4WL/4WR 翻页；stub 替换为真页；`DETAILED_ITEMS` 50 原文 golden + 并集/互斥测试）。
- **m62**：Movies 28 项（含 39–42）→ 并集 50；KEY91 切 Still/Movies 示例（宿主）或按媒体自动；文档/收口。
- 可选：真实 CUA 点击 PLAY/4WL/4WR/4WOK 实点复核（m51 探针是 7 键旧布局，需新探针）；全量 525 gate；clean-clone；文档收口。

## 8. 追记（m61，19:2x）

- `pb_detail_stub` 已由 m61 真页替换：`render_pb_detail(part=1|2)`（Still p1 1–38 + Page2 43–50 = 46 项；`DETAILED_ITEMS` 50 原文 golden/并集；`fields_drawn=46, fields_total=50`；Movies 28 项仍 m62）；`CAPTION_PB_DETAIL_STUB`/stub 函数/旧 `pb-detail-stub.png` 删除；`PB_MODE_PAGES[1]` → `pb_detail`。本文件 §0/§2.3/§6 关于「m60 stub」的表述是 m60 时点事实；m61 后 525→528、全量 525 结果仍为 m60 历史记录。见 `m61_detailed_still.md`。
