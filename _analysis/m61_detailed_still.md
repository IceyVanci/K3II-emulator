# m61：Detailed Information Display · Still 两页（v19.0 第 3 片）—— 46 项近似版式 + 50 字段并集 golden（2026-12-17 19:22–19:3x 本机）

> 设计：`_analysis/m59_playback_design.md` §1.3/§2.3/§2.4/§4/§5（playback-designer）；基线 `f774b3a`（m60 后全量绿 525）。
> 回放照片全部**占位**；图标为自绘近似；数值为手册示例；非固件像素、非真机截图。

## 0. 一句话

把 m60 的 `pb_detail_stub` 换成真页：**`render_pb_detail(part=1|2)`**——Still 第 1 页 **1–38（38 项）** + Page 2 **43–50（8 项）+ 回显 1,2,3,5,6,7,8**；`DETAILED_ITEMS` **50 字段原文** golden、`DETAILED_STILL_P1_IDS / PAGE2_IDS / STILL_IDS(46) / MOVIE_IDS(28)` 编号集；Still 两页 = **46 项**（`fields_drawn=46, fields_total=50`，Movies 28 项仍 m62 未画：`movies_implemented=False`）。状态机：确认 Detailed 从 p1 起；`4WR` 下一页 / `4WL` 上一页（边界 no-op；取消浮层保留当前 part；离开再进重置 1）。测试 525→**528**；新图 `pb-detail-p1/p2.png` + 合图更新；stub 函数/常量与旧图删除。

## 1. 设计口径（关键事实）

- **50 不是一屏**：Still p1 1–38（38）+ Still Page 2 43–50（8）+ Movies 28（含 39–42）= 并集 50。单屏最多 38；m61 画 46（1–38 + 43–50）；39–42 只在 Movies。
- 三组编号关系：`STILL_P1 ∩ PAGE2 = ∅`、`PAGE2 ∩ MOVIE = ∅`（43–50 不在 Movies）；`MOVIE ∩ STILL_P1` = Movies 去掉 39–42 的 24 项；并集 1..50。
- 字段原文 50 项与设计报告 §5 逐项一致（可核对 `DETAILED_ITEMS`）。

## 2. 代码改动（`k3ii/ui/realscreen.py`）

### 2.1 常量
- `DETAILED_ITEMS`（50 原文）；`DETAILED_STILL_P1_IDS = 1..38`；`DETAILED_PAGE2_IDS = (43..50)`；`DETAILED_STILL_IDS`（46）；`DETAILED_MOVIE_IDS`（28 编号，m62 用）；`DETAILED_STILL_EXAMPLE`（手册示例：P/SHIFT、100-0001、+1.0、1/2000、F2.8、AF.S、1600、+1.5、SPOT、5000K、G1A1、HDR AUTO、55.0mm、JPEG、24M、sRGB、05/05/2015 10:30 AM、0m、123°、N 36°45.410'、W140°02.000'、05/05/2015 10:00:00、ABC…XYZ、123456）。
- `CAPTION_PB_DETAIL`（印刷 p.14–15 / PDF p.16–17；宿主绘制/占位/示例/非固件像素；m61=Still p1+Page2 46 项，Movies m62）；删除 `CAPTION_PB_DETAIL_STUB`。
- `PB_MODE_PAGES = ("pb_std","pb_detail","pb_hist","pb_hist_rgb","pb_none")`（模块级与类一致；m60 残留 stub 名修正）。

### 2.2 渲染（`render_pb_detail(part=1|2)`；480×320 RGB；其它 part → ValueError）
- 共用：缩略图占位 `(6,6)-(112,88)` + 旋转角标 `_pb_rot_badge`（#2）；P+SHIFT（#3，26px/7px）；Wi-Fi `_wifi(194,18)`、`_pb_lock_icon`（#6）、`_pb_card_icon`（#7）、100-0001 右对齐 376（#8）；底部 ▼ 与 6px（自动缩字）脚注。
- **part=1（Still p1，1–38）**：`_filter_pad`（#4）；行2 `_pb_drive_mini`（#9）、`_pb_flash_icon`（#10）、±框 `_text("±")`+`+1.0`（#11）、波纹框（#12）；主区行1 `1/2000`（#13）`F2.8`（#14）`SR` 框（#15）`AF.S`（#18）暗 AF 框 `(268,96)-(378,158)`+内点（#20）；行2 `ISO`+`1600`（#16）±框+`+1.5`（#17）`_pb_meter_icon`+`SPOT`（#19）；行3 `5000K`（#21）`WB`+`G1A1`（#22）`HDR`+`AUTO`（#23）`55.0mm`（#24）；行4 `JPEG`（#25）`24M` 框（#26）`_pb_stars` 3 星（#27）`_pb_feature_icon`×7 @168+30k（#29–35）；底行 `sRGB`（#28）+ 日期/时间（#38）；右栏 `(382,4)-(476,306)`：#36 `_pb_ci_setting_icon` + #37 七行 `_pb_param_icon`+`±0`（y68+34i）。
- **part=2（Still Page 2；新字段 43–50）**：无 #4/#9–12/#18–20；右半 `_pb_alt_icon`+`0m`（#43）、`_pb_compass_icon`+`123°`（#44）、`_pb_globe_icon`+`N 36°45.410'`（#45）、`_pb_globe_icon`+`W140°02.000'`（#46，右对齐 378）；`_pb_clock_icon` 两行 + `05/05/2015` / `10:00:00`（#47）；`_pb_person_icon` + `ABCDEFGHIJKLMNOPQRSTUVWXYZ`（#49）；`_pb_warn_icon` + `123456`（#48）；© 圈 + 同串（#50）+ 第二次警告（#48）；分隔线。
- 删除 `render_pb_detail_stub()`；`_demo` 改为存 p1/p2。

### 2.3 状态机 / info
- `PB_PAGES`/`CAPTIONS`/`SOURCES` 的 `pb_detail_stub` → `pb_detail`；`__init__`/`_enter_playback` 增 `_pb_detail_part=1`。
- `_render("pb_detail")` → `render_pb_detail(self._pb_detail_part)`；info：`detail_implemented=True, detail_part, detail_pages=2, fields_drawn=46, fields_total=50, fields_on_page=38|15, movies_implemented=False, playback_image_placeholder=True`。
- `_handle_playback_key`：4WOK 确认 = pb_detail 时 `_pb_detail_part=1`；非浮层 4WL/4WR 在 `pb_detail`：`4WR`→part2 / `4WL`→part1；已在目标页返回 False（边界 no-op）；其它页仍 False。浮层取消/其他键不变（取消保留 part）。

## 3. 测试（525 → 528）

- 更新 m60 相关：selection 测试（pb_detail/CAPTION_PB_DETAIL/PB_MODE_PAGES）、Histogram 测试（Detailed 页 4WL/4WR 现在翻页而非 no-op）、renders 测试（stub→detail1/detail2，p1≠p2）、captions/info 测试（detail_implemented True、fields_drawn 46、fields_total 50、fields_on_page 38/15、movies_implemented False）。
- 新增 3 条：
  1. `test_detailed_items_and_id_sets_cover_union_50`：`DETAILED_ITEMS == DETAILED_GOLDEN`（50 原文）；P1=1..38、PAGE2=43..50、STILL=46、MOVIE=28；集合关系与并集 1..50；39–42 仅 Movies；2/10/11/12/18/20/23/27/28/30–34 仅在 Still。
  2. `test_detailed_render_pages_size_and_pixels`：p1/p2 480×320 RGB、不同、确定性（在 renders 测）；非法 part 0/3 抛 ValueError；关键区块 non-BG 像素：p1 缩略图≥800 / AF 暗框≥200 / 右栏≥500 / 29–35 图标带≥400 / 底行≥500；p2 高度-经纬度区≥250 / Photographer+warning≥400 / Copyright+warning≥400。
  3. `test_detailed_state_paging_reset_and_info`：进入=part1；4WR→2 / fields_on_page 15；退出再进重置 1；经 Histogram 再回 Detailed=1；p2 开浮层取消保留 part2；info 各字段。
- 实测：聚焦三文件 `pytest tests/test_ui_realscreen.py tests/test_ui_matrix_keys.py tests/test_ui_keylabels.py -q -o addopts=` → **38 passed**（realscreen 23 + matrix 10 + keylabels 5；2.66 s）；`--collect-only` → **528**。

## 4. 图片（`_analysis/m60_refresh_playback_previews.py` 更新；docs/images）

- 新增：`k3ii-realscreen-pb-detail-p1.png` **c671b4042398**（24,486 B）、`-pb-detail-p2.png` **8aeb86f6971b**（24,468 B）；合图 `k3ii-realscreen-playback.png` **404815991fd1**（1472×1086；7 屏 3 列）。
- 删除：`k3ii-realscreen-pb-detail-stub.png`（m60 stub；被 p1/p2 替代）。其它 pb 图不变（select `9b62343de719`、hist `051110fed42b`、hist-rgb `d886b4ae634d`、std `77141e4fd550`、none `556bde01195f`）；status/panel/select/liveview/four/window 不变。

## 5. 门禁（m61 后）

- 19:31:5x `sandbox_gate.py --fast` → **四项全通过 31.8 s**（verify_all 20.2 s / verify_lv 10.9 s / consistency 0.7 s）；consistency 一致（入口/README 528；源文件 def 514）；`m41_doc_audit` 162/162/0；collect **528**。
- （首次 consistency 曾因入口把 528 写成 `**测试 528 项**`、正则先抓到 m61 行里的 `**46 项**` 而报 46；改回 `测试 **528 项**` 后一致。记录防回归。）
- **全量 528（m61 后）**：19:32:31→**19:39:11**，**527 passed, 1 skipped, 1 warning in 366.96 s**；verify_all 20.2 s、verify_lv 10.7 s、consistency 0.7 s → **四项全通过 399.4 s**（`m61_gate_full_528_1933.txt`；`m61_final_gate.md`）。verify_evening 留待 m62 收口/下轮。

## 6. 诚实边界

- Still 两页共 46 项有近似图形/文字；**Movies 28 项（含 39–42）未画**（m62）；50 字段是并集，不是一屏。
- 图标全为**自绘近似**（滤镜/锁/卡槽/驱动/闪光/测光/星形/29–35 七校正图标/#36/#37 七参数图标等），不能逐像素确认；#37 只有 7 行「图标+±0」，不画 7 个参数名（手册屏上无文字）；#48 的 `123456` 含义未知，原样示例串；`P/SHIFT` 据页图（图例未单列）。
- 回放照片/缩略图全部为占位（非拍摄图像/非手册照片）；数值为手册示例；4WL/4WR 翻页是宿主替代手册 ▲▼（读图推断），不是真机按键验证；非固件像素、非真机截图；不碰固件/基线/镜像。

## 7. 下一步（v19.0）

- **m62 Movies 28 项**：`render_pb_detail_movie()`（28 字段、含 39–42；无 2,10,11,12,18,20,23,27,28,30–34；3 变摄像机图标；示例 1/125、F8.0、ISO 1600、0.0、5000K、G1A1、55.0mm、10'10"、FHD、Movie、30p）；宿主 KEY91 在 Detailed 页切 Still/Movies 示例（或独立页），随后并集 50 闭环；文档/README/入口/收口。
- 或先：真实 CUA 点击 PLAY/4WL/4WR/DISP/4WOK 实点复核 + 全量 528 gate + verify_evening。

## 8. 追记（m62，19:5x）

- Movies 28 项已由 m62 实现（`render_pb_detail_movie()`；KEY91 仅在 pb_detail 页切 Still↔Movies 宿主示例）；`movies_implemented` 现为 True、`info` 增 `detail_kind`（still/movie）、`fields_drawn` 28/46、`fields_on_page` 28/38/15、`detail_pages` 1/2。测试 528→**530**（+2）。本文件 m61 正文写「movies_implemented=False / Movies m62 未画」为 m61 时点事实；全量 528 结果属 m61 历史记录。
