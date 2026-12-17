# PENTAX K-3 II · 自主推进记录 v19.0（2026-12-17 晚场）

> 对计划：[v19.0 计划](PENTAX-K3II-自主推进计划-v19.0-2026-12-17.md)；上一轮：[自主推进-12-17（v18.0）](PENTAX-K3II-自主推进-2026-12-17.md)。时间本机 `Get-Date`，数字实测。

## 1. 18:36–18:40 · 新 goal 启动 + 基线 + 计划 + 两路只读调研

- 18:36:03 本机新 goal「继续持续自主推进项目」（id `goal-8977eb7a-7a41-4320-bb3e-7f587ca9c441`, rev 1）。复核：HEAD `92c0470`、clean、python 0。
- 18:37:10 `sandbox_gate.py --fast` → **四项全通过 46.1 s**（verify_all 29.0 s / verify_lv 15.5 s / consistency 1.6 s）；`pytest --collect-only` → **518**；`git status` 0。
- 18:39 v19.0 计划落盘；方向：**m59 Status 图标补齐**（#3/#21/#24 等）→ **m60 Playback 轻量屏组**（PLAY 宿主演示键 + selection 5 项 + Histogram 14 字段；回放画面占位）→ **m61 Detailed 50 字段（拉伸）** → m62 可选（Control Panel 手册 A 模式版式等）。
- 18:38 两路只读设计调研（Agent Teams）：`status-icon-analyst` → `_analysis/m59_status_icons_design.md`；`playback-designer` → `_analysis/m59_playback_design.md`。
- README 顶部、入口 2026-12-17、计划互链已更新；提交见下。

## 2. 18:55–19:01 · m59（v19.0 第 1 片）：Status 图标补齐 → 26/26

- 设计调研交付 `_analysis/m59_status_icons_design.md`（status-icon-analyst，18:55；原型 `m59_status_proto.png` sha `EFCA48…77FA`）：#3 顶栏竖片+方框+斜笔（x104..130/y7..25）、#21 右簇顶部盾形徽章+内框（x341..379/y163..184）、#24 右簇右侧照片+8 辐色轮（x402..446/y188..223）、#11 对角 ± 方框（(250,39)-(266,55)，无数值）；#14/#23 不换位（页图引线矛盾→按可见 SPOT 归属）。
- 实现：`realscreen.py` 新增 `_filter_pad/_drive_badge/_custom_image_icon/_evcomp_icon`；SPOT anchor 186→192；`STATUS_LIST_ONLY = ()`；注释/docstring 更新。并发草稿问题（徽章压 ISO 框底边、画板贴星标、EV 参数误当颜色致红框）按原型修正；最终 `render_status()` 与原型**逐字节相同**（sha `efca484d93706acca827c11f1d6df60c685ee76a6d0268956faf1617140277fa`）。
- 像素实测（旧→新）：#3 区 non-BG 0→156；#21 徽章顶条 0→32；#24 区 0→746；(250,39) PANEL→TEXT。
- 测试：`test_status_drawn_field_coverage_is_honest` 改 `STATUS_LIST_ONLY==()`/26；新增 `test_status_icons_are_actually_drawn`（4 条 pixel guard）；realscreen 14 passed（聚焦 29 passed / 1.94 s）；collect **518→519**。
- 图/文档：docs/images 重生成——status `efca484d9370`（18,916 B）、select `714bd8c72b58`、four `15e94501457e`；panel/liveview 不变。README（顶部/§0.5.2/测试数 519）、入口 2026-12-17（§1/§4/§5/§6/§8）、m53/m56/m51/m54 追记同步。
- 门禁：19:00:5x `--fast` **32.2 s 四绿**（verify_all 20.4 / verify_lv 11.0 / consistency 0.8）；consistency 一致（519；源 def 505）；doc audit 162/162/0。
- 报告 `_analysis/m59_status_icons.md` + 设计 `m59_status_icons_design.md`；提交 `3c73e69`（19:01）。

## 3. 19:04–19:2x · m60（v19.0 第 2 片）：Playback 组（11 键条 + PLAY + selection 5 项 + Histogram + Standard/None + Detailed stub）

- 设计：`_analysis/m59_playback_design.md`（playback-designer，19:04；165 行）：50 字段=Still p1 38+Page2 8+Movies 28 并集（非一屏）；5 模式/14 字段原文；11 键入口 `KEY_ORDER+(LIVE,PLAY,4WL,4WR,4WOK)`；浮层/Histogram/Stub 480×320 坐标；m61/m62 切片。
- 代码 `realscreen.py`：`PB_DISPLAY_MODES/PB_MODE_PAGES/PB_HIST_ITEMS/PB_STD_EXAMPLE/PB_HIST_EXAMPLE` + 5 caption；`_photo_placeholder/_pb_flash_icon/_pb_footer/_pb_top_hist/_pb_bottom_bar/_pb_mode_icon`；`render_pb_standard/none/detail_stub/select(selected)/hist(kind)`；`RealStatusSource` 增 PLAY/Playback 状态机（`_before_playback/_pb_mode/_pb_sel`，KEY8F 浮层开关、4WL/4WR 高亮或 Brightness↔RGB、4WOK 确认、PLAY 退出、LIVE 忽略）；`info` 增 playback_image_placeholder/options/selected/select_implemented/fields/hist_kind/detail_implemented/fields_total；`_demo` 增 6 图。
- `keylabels.REALSCREEN_KEY_ORDER` → 11 键；`PLAY` 不进 MATRIX_LABELS/KEY_LABELS（走 `_on_direct_without_fold`）；`run_ui` help/usage/mode 更新（Playback 组/11 键/页码双标）。
- 预览目视：selection（压暗 Standard+盒+5 图标/高亮+提示）、Standard/None、Brightness、RGB、stub 均可读；首版 RGB 长脚注越界 → `_pb_footer` 自动缩字号（≤474px）。
- 测试：更新 2 条旧断言（11 键/PLAY not matrix）；新增 6 条 PB 测试（模式/14 字段 golden；PLAY 进出回原页+LIVE 忽略；浮层循环/确认/取消；Histogram 切换；渲染 480×320 确定性差异；caption/source/info）；realscreen 20 条；聚焦 35 passed（20+10+5；2.21 s）；collect 519→**525**。
- 图：新增 `k3ii-realscreen-pb-{select,hist,hist-rgb,standard,none,detail-stub}.png` + `k3ii-realscreen-playback.png`（1472×734）；重生成 `k3ii-realscreen-window.png`（11 键；`9847f01570b0`）；status/select/panel/liveview/four 不变。
- 报告 `_analysis/m60_playback.md`；文档：README 顶部/§0.5.2（+Playback 行/预览图/键条 11 键/525）、入口 2026-12-17（§1/§4/§5/§6/§8）、计划行更新。
- 门禁：19:13:1x `--fast` **32.2 s 四绿**（verify_all 20.5 / verify_lv 10.9 / consistency 0.7）；consistency 一致（525；源 def 511）；doc audit 162/162/0；**全量 525：19:14:12→19:20:40，524 passed, 1 skipped in 367.32 s；check_all 399.7 s**（`m60_final_gate.md`）。提交 `f310b93`（19:14）。
- 下一步：**m61 Detailed Still**（p1 1–38 + Page2 43–50 = 46 项；4WL/4WR 翻页；stub 换真页；DETAILED_ITEMS 50 原文/并集测试）→ m62 Movies 28（并集 50）。

## 4. 19:22–19:3x · m61（v19.0 第 3 片）：Detailed Information Display · Still 两页（46 项；50 字段并集 golden）

- 常量：`DETAILED_ITEMS`（50 原文）、`DETAILED_STILL_P1_IDS`（1..38）、`DETAILED_PAGE2_IDS`（43..50）、`DETAILED_STILL_IDS`（46）、`DETAILED_MOVIE_IDS`（28，m62）、`DETAILED_STILL_EXAMPLE`、`CAPTION_PB_DETAIL`；`PB_MODE_PAGES`/`PB_PAGES`/`CAPTIONS`/`SOURCES` 的 `pb_detail_stub` → `pb_detail`；删除 `render_pb_detail_stub`/`CAPTION_PB_DETAIL_STUB`/旧 stub 图。
- 渲染 `render_pb_detail(part=1|2)`：p1 1–38（缩略图+角标、P/SHIFT、滤镜/WiFi/锁/卡槽/100-0001、驱动/闪光/+1.0/色散、1/2000 F2.8 SR AF.S AF框、ISO 1600 +1.5 SPOT、5000K WB G1A1 HDR AUTO 55.0mm、JPEG 24M ★★★+7 图标、sRGB 日期时间、右栏 #36+7×±0）；p2 43–50（0m/123°/N…/W…/UTC 两行/Photographer+warnings/Copyright+warning + 回显）；自绘图标 helpers 15 个；非法 part 抛 ValueError。
- 状态：`_pb_detail_part`；确认 pb_detail 重置 1；4WR 下一页/4WL 上一页（边界 no-op False）；取消保留 part；退出再进重置；info：detail_implemented True、fields_drawn 46、fields_total 50、fields_on_page 38/15、detail_pages 2、movies_implemented False。
- 预览目视：p1 密集但无重叠（左/中/右栏清晰；底部日期完整）；p2 0m/123°/经纬度/UTC/两串+警告可读；合图 7 屏 3 列（1472×1086）。
- 测试：更新 4 条 m60 测试（pb_detail/翻页/渲染/info）；新增 3 条（golden+并集 50、渲染+像素、翻页/重置/info）；realscreen 23 条；聚焦 38 passed（23+10+5；2.66 s）；collect 525→**528**。
- 图：新增 `pb-detail-p1.png` `c671b4042398`、`pb-detail-p2.png` `8aeb86f6971b`；合图 `404815991fd1`；`pb-detail-stub.png` 删除；其它图不变。
- 报告 `_analysis/m61_detailed_still.md`；README（顶部/§0.5.2 表两行/预览说明/528）、入口（§1/§4/§5/§6/§8）、计划行更新。
- 门禁：19:31:5x `--fast` **31.8 s 四绿**（verify_all 20.2 / verify_lv 10.9 / consistency 0.7）；consistency 一致（528；源 def 514；首次入口 `**测试 528 项**` 被正则抓到 m61 行 `**46 项**` → 改回 `测试 **528 项**` 后一致）；doc audit 162/162/0；**全量 528：19:32:31→19:39:11，527 passed, 1 skipped in 366.96 s；check_all 399.4 s**（`m61_final_gate.md`）。提交 `0289ce5`（19:32）。
- 下一步：**m62 Movies 28 项**（含 39–42；KEY91 切 Still/Movies 宿主示例；并集 50 闭环）→ 收口。

## 5. 19:40–19:5x · m62（v19.0 第 4 片）：Detailed Movies 28 项 + KEY91 Still/Movies 宿主示例 → 并集 50 闭环

- 常量：`DETAILED_MOVIE_EXAMPLE`（10'10"/1/125/F8.0/1600/0.0/5000K/G1A1/55.0mm/Movie/FHD/30p/AUTO/L/R/date）；`CAPTION_PB_DETAIL_MOVIE`。
- 渲染：`render_pb_detail_movie()` + `_pb_movie_camera_icon`/`_pb_mic_icon`（28 项：摄像机、滤镜/WiFi/锁/卡槽/100-0001、驱动、10'10"、1/125 F8.0 SR 麦克风 AUTO L R、ISO 1600 ±0.0 测光图标、5000K WB G1A1 55.0mm、Movie FHD 30p 两个 AUTO 图标、date/time、右栏 #36+7×±0；无 SPOT/无 sRGB/无 2,10,11,12,18,20,23,27,28,30–34）。
- 状态：`_pb_detail_kind`（still/movie）；KEY91 仅 pb_detail 页切示例（非真机切媒体键；其它页 False）；切 Movies/回 Still/确认/进入 重置 part=1；Movies 单页 4WL/4WR no-op；`info`：detail_kind、detail_part、detail_pages 1/2、fields_drawn 28/46、fields_on_page 28/38/15、fields_total 50、movies_implemented True；caption 切换。
- 测试：更新 m61 断言（movies_implemented True/detail_kind still）；新增 2 条（Movies 示例/渲染/像素；KEY91 切换/caption/info/重置/非 Detailed 不动作）；realscreen 25 条；聚焦 40 passed（25+10+5；2.99 s）；collect 528→**530**。
- 图：新增 `pb-detail-movie.png` `9d1aaa014981`（22,298 B）；合图 `0a2d0bfd09bd`（1472×1086，8 屏）；其它不变。
- 报告 `_analysis/m62_detailed_movies.md`；README（顶部/§0.5.2 Movies 行/530）、入口（§1/§4/§5/§6/§8）、计划行更新。
- 门禁：19:45:3x `--fast` **32.1 s 四绿**（verify_all 20.4 / verify_lv 10.9 / consistency 0.7）；consistency 一致（530；源 def 516）；doc audit 162/162/0；**全量 530：19:46:38→19:53:22，529 passed, 1 skipped in 371.90 s；check_all 404.8 s**（`m62_final_gate.md`）；**verify_evening 16 OK / 0 FAIL**（19:53:38–19:55:38）；selfcheck 4 源 OK；demo --fast exit 0；collect 530。提交 `6902ee2`（19:46）+ 终检报告提交。
- 下一步：v19.0 收口（全量 530 + verify_evening + soak e62 + clean-clone + 入口/收口文档）。

## 6. 20:01–20:03 · 收尾（用户要求「对当前任务步骤进行收尾，汇报进度与接下来的方向」）

- **20:01 用户要求收尾**；当时 soak e62（19:56:51 启动，v19 最终代码 `36878c2`；run1 进行中）→ **20:02:08 停止 job；无 python 残留；ledger state=running/completed 0（0/3）**；目录移 `_analysis/refs/soak_e62_aborted_2002/` 存档。**非测试失败/非崩溃，仅人为停止**；e62 未作稳定性已验证据；下轮可续（同 `--out _analysis/soak/e62 --label e62-v19-final`）。
- **m64 clean-clone**（19:58–19:59:42）：`git archive HEAD`（36878c2）→ 3805 文件（3803 tracked + 2 ignored 资产）；副本内 selfcheck 4 源 OK、聚焦 40 passed（2.93 s）、`--fast` **36.8 s 四绿**、demo exit 0；clone/zip 清理；报告 `m64_clean_clone_v19.md`。
- 文档：`收口-v19.0-2026-12-17.md`（101 行，事实+边界+提交清单+下一步）；入口 2026-12-17 header 指向 v19.0；README 顶部「最新」指向 v19.0；计划 row5 完成；本记录 §6。提交见 `git log -1`。
- **进度结论**：v19.0（18:36–20:03）四片 m59–m62 全部完成；测试 518→**530**；全量 **529 passed,1 skipped/371.90 s**（19:53:22）；verify_evening **16 OK**（19:55:38）；fast 32.1 s 四绿；clean-clone 通过；**未完成**：soak e62（0/3 中断）、CUA 实点 Playback 键（m63 可选）、Control Panel 手册 A 模式真版式/竖直版式等（见收口 §6）。