# m62：Detailed Movies 28 项 + KEY91 Still/Movies 宿主示例切换（v19.0 第 4 片）—— 并集 50 闭环（2026-12-17 19:40–19:5x 本机）

> 设计：`_analysis/m59_playback_design.md` §1.3 Movies 差异 / §2 / §4 m62；手册 印刷 p.14–15（PDF p.16–17）Movies 页图 `m59_pdf_movie_hi2.png`、`m59_p16_movie_map_hi2.png`。
> 回放照片全部**占位**；图标自绘近似；数值为手册示例；非固件像素、非真机截图。

## 0. 一句话

补上 **Detailed Information Display · Movies** 变体：`render_pb_detail_movie()`（480×320；**28 项** = Still p1 的 24 项无 2/10/11/12/18/20/23/27/28/30–34 + **39–42**：`10'10"` 时长、麦克风+AUTO 录音电平、L/R 声音、30p 帧率；3 改摄像机、39/40/41/42、无 SPOT 文本/无 sRGB）。`DETAILED_MOVIE_EXAMPLE`、`CAPTION_PB_DETAIL_MOVIE`；状态增 `_pb_detail_kind`（still/movie）；**KEY91 仅在 pb_detail 页**切 Still↔Movies **宿主示例**（真机按媒体类型自动；0x21 未定名，不是真机切媒体键）；切换/确认/退出后回 Still p1；Movies 单页 4WL/4WR no-op；`info` 增 `detail_kind`、`fields_drawn` 28/46、`fields_on_page` 28/38/15、`detail_pages` 1/2、`movies_implemented=True`。**50 字段并集闭环**（Still 46 + Movies 28；重叠 24，Movies 新 39–42；三组=1..50，不是一屏）。测试 528→**530**（+2）；新图 `pb-detail-movie.png` + 合图更新。

## 1. 代码改动（`k3ii/ui/realscreen.py`）

- 常量：`DETAILED_MOVIE_EXAMPLE`（file 100-0001、duration `10'10"`、1/125、F8.0、1600、0.0、5000K、G1A1、55.0mm、Movie、FHD、30p、AUTO、L、R、05/05/2015、10:30 AM）；`CAPTION_PB_DETAIL_MOVIE`（印刷 p.14–15/PDF p.16–17；宿主绘制/占位/示例/非固件像素；Movies 28 项；KEY91 切 Still/Movies 为宿主示例）。
- 渲染 `render_pb_detail_movie(width, height)` + `_pb_movie_camera_icon`、`_pb_mic_icon`：
  - 缩略图占位 `(6,6)-(112,88)`（无 #2 旋转角标——Movies 页图无）；
  - 顶带：摄像机（#3 Movies 变体）、`_filter_pad`（#4）、`_wifi(194,18)`（#5）、锁（#6）、卡（#7）、100-0001 右对齐 376（#8）；
  - 行2：`_pb_drive_mini`（#9）+ `10'10"` 24px 右对齐 378（#39）；
  - 主行1：`1/125`（#13）`F8.0`（#14）SR 框（#15）麦克风+AUTO（#40）L/R 椭圆徽标 `(300..320)/(326..346,100..122)`（#41）；
  - 主行2：`ISO 1600`（#16）±框+`0.0`（#17）`_pb_meter_icon(204,136)`（#19；无 SPOT 文本、无 #18/#20）；
  - 行3：`5000K`（#21）`WB G1A1`（#22）`55.0mm`（#24）；
  - 行4：`Movie`（#25）`FHD` 框（#26）`30p`（#42）`AUTO` 圆箭头框（#29）与 `AUTO` 方框（#35）；
  - 底行：仅 `05/05/2015   10:30 AM`（#38；无 #28 sRGB）；右栏 #36 + 7×(#37 参数图标 + ±0)；▼ 与脚注。
- 状态：`__init__`/`_enter_playback`/4WOK 确认 pb_detail/KEY91 切换 时把 `_pb_detail_kind` 置 `"still"`（切 Movies 时 part=1；回 Still 也 part=1）；`_render("pb_detail")` 按 kind 选 `render_pb_detail_movie()` / `render_pb_detail(part)`；`info` 按 kind 输出 detail_kind/detail_part/detail_pages/fields_drawn/fields_on_page/fields_total 50/movies_implemented True；captions 切换（`CAPTION_PB_DETAIL` ↔ `CAPTION_PB_DETAIL_MOVIE`）。
- `_handle_playback_key`：浮层外、`page=="pb_detail"` 时 `KEY91` → 切 kind（返回 True）；其它页 KEY91 → False；Movies 单页 `4WL/4WR` → False；`4WR` 翻页仅在 Still。
- `_demo` 增 `k3ii_realscreen_pb_detail_movie.png`。

## 2. 测试（528 → 530）

- 更新 m61 断言：`movies_implemented is True`、`detail_kind == "still"`（captions 测试与 state 测试）。
- 新增 2 条：
  1. `test_detailed_movie_example_and_render`：`DETAILED_MOVIE_EXAMPLE` 关键值（10'10"/1/125/F8.0/1600/0.0/5000K/G1A1/55.0mm/Movie/FHD/30p/AUTO/L/R/date/time/file）；`DETAILED_MOVIE_IDS` 28 且含 39–42；`render_pb_detail_movie()` 480×320 RGB、确定性、≠Still p1/p2；关键区块 non-BG（缩略图≥800、10'10"≥80、mic/AUTO+L/R≥150、Movie/FHD/30p/两 AUTO≥400、date≥400、右栏≥500）。
  2. `test_detailed_movie_toggle_caption_and_info`：进入=Still p1；KEY91 → Movies（page 仍 pb_detail；caption=CAPTION_PB_DETAIL_MOVIE；detail_kind movie、fields_drawn 28、fields_on_page 28、detail_pages 1、movies_implemented True；4WL/4WR/4WOK no-op）；KEY91 回 Still；p2 后切 Movies 再回 Still = part1；非 Detailed 页（pb_hist）KEY91 False；经浮层确认 1 总回 Still p1；退出再进 Still。
- 实测：聚焦 `pytest tests/test_ui_realscreen.py tests/test_ui_matrix_keys.py tests/test_ui_keylabels.py -q -o addopts=` → **40 passed**（realscreen 25 + matrix 10 + keylabels 5；2.99 s）；collect **530**（528+2）。

## 3. 图片（`_analysis/m60_refresh_playback_previews.py` 已含 8 屏）

- 新增：`k3ii-realscreen-pb-detail-movie.png` **9d1aaa014981**（22,298 B）；合图 `k3ii-realscreen-playback.png` **0a2d0bfd09bd**（1472×1086；8 屏：selection/hist/rgb；detail p1/p2/movie；std/none）。
- 其它 pb 图不变（detail p1 `c671b4042398`、p2 `8aeb86f6971b`、select `9b62343de719`、hist `051110fed42b`、hist-rgb `d886b4ae634d`、std `77141e4fd550`、none `556bde01195f`）；status/panel/select/liveview/four/window 不变。

## 4. 门禁（m62 后）

- 19:45:3x `sandbox_gate.py --fast` → **四项全通过 32.1 s**（verify_all 20.4 s / verify_lv 10.9 s / consistency 0.7 s）；consistency 一致（入口/README 530；源 def 516）；`m41_doc_audit` 162/162/0；collect **530**。
- **全量 530（m62 后）**：19:46:38→**19:53:22**，**529 passed, 1 skipped, 1 warning in 371.90 s**；verify_all 20.3 s、verify_lv 11.0 s、consistency 0.7 s → **四项全通过 404.8 s**（`m62_gate_full_530_1947.txt`；`m62_final_gate.md`）。
- **verify_evening（m62 后）**：**16×[OK]，0 FAIL；全部通过**（19:53:38–19:55:38；`m62_verify_evening_1954.txt`）；doc audit 162/162/0；selfcheck 4 源 OK；demo --fast exit 0。

## 5. 诚实边界

- Movies 28 项均有近似图形/文字；**不是真机按媒体自动切换**——KEY91 切 Still/Movies 仅**宿主示例**（KEY91=0x21 仍未定名；真机按媒体类型自动）；Movies 单页不翻页。
- 图标自绘近似（摄像机/麦克风/圆箭头 AUTO/方框 AUTO 等不能逐像素确认）；无 SPOT 文本/无 sRGB/无 2,10,11,12,18,20,23,27,28,30–34 按 Movies 页图与编号表；示例值来自手册 Movies 页；回放照片仍占位；非固件像素、非真机截图；不碰固件/基线/镜像。
- 50 字段并集：Still p1 38 + Page2 8 + Movies 28（重叠 24 + Movies 新 39–42）→ 1..50；**不是一屏 50 项**。

## 6. 下一步（v19.0 收口）

- 全量 530 gate + verify_evening + doc audit + consistency + selfcheck + demo；soak e62（最终代码）；clean-clone 复核（同 m58 方法）；新入口/收口 v19.0 或在 2026-12-17 入口追加 v19.0 段；可选 CUA 实点（PLAY/DISP/4WL/4WR/4WOK/KEY91）与 Control Panel 版式。
