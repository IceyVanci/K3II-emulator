# m59 Playback 屏组设计（只读研究 · 设计稿，2026-12-17）

**范围**：Playback 屏组（selection 浮层 / Detailed 50 字段 / Histogram 14 字段）+ 入口键条 + v19.0 切片。只读研究，未改源码/测试/既有文档；只写本文件；`_analysis/refs/m59_*` 为 gitignored 临时放大图。
**一句话**：可做但要把“50 字段”拆成 3 张图（Still p1 38 项 + Page 2 的 43–50 + Movies 28 项），先 m60 做 11 键入口 + 5 项浮层 + 两套直方图，再 m61 Still 46 项、m62 Movies 补齐并集 50。**回放照片无来源→占位；值全是手册示例；非固件像素。**

## 0. 证据与页码（印刷页 = PDF 页 − 2）

- 页图：`_analysis/refs/pages/p16.png`（印刷 14）、`p17.png`（印刷 15）；入口 印刷 p.36 = PDF p.38；键名 印刷 p.9 = PDF p.11。
- 本次用 PyMuPDF 重渲 260 dpi（`_analysis/refs/m59_pdf_p16_260.png`、`m59_pdf_p17_260.png`）并裁出（均在 `_analysis/refs/`，gitignored）：
  - Selection：`m59_pdf_selection_hi2.png`、图标放大 `m59_p16_selection_icons_hi.png`
  - Detailed：`m59_pdf_still_hi2.png`、`m59_pdf_movie_hi2.png`、`m59_pdf_page2_hi.png`；编号分区 `m59_p16_still_map_hi2.png`、`m59_p16_movie_map_hi2.png`、`m59_p16_page2_map_hi2.png`
  - Histogram：`m59_pdf_hist_bright_hi.png`、`m59_pdf_hist_rgb_hi.png`
- 既有 m47 裁剪在 `_analysis/`：`m47_routea_p16_playback_select_hi.png`、`m47_routea_p16_detailed_still_hi.png`、`m47_routea_p17_histogram.png`。
- **读图边界**：手册屏幕在 PDF 上仅约 103×61 px，小图标不能逐像素辨认 → 下文图标全为近似；可读清的文字/数值按页图。
- **txt 里的字母是图标抽字**：G=INFO button、CD=◀▶、E=OK、AB=▲▼、3=Playback button（p.9 键名表 txt 443–447、470–472）。不能按字面当键名。

## 1. 手册事实（读页图 + txt 核对）

### 1.1 入口/切换原文
- 印刷 p.9（PDF p.11）txt 443–447：f **Playback button (3)** — “Switches to playback mode. (p.36) Press the button again to switch to capture mode.”；g **INFO button (G)** — “Changes the style of the display on the monitor. (p.10, p.14)”。
- PDF p.38（印刷 p.36）txt 3270–3274：“1 Press 3. The camera enters playback mode and the most recently captured image is displayed (single image display).”
- PDF p.16（印刷 p.14）txt 1088–1091：“… Press G to change the type of information displayed in single image display. Use CD to select the type and press E.”
- memo txt 1092–1098：选择跨关开机保留；若 A4 [Memory]→[Playback Info Display]=S(Off)，开机总先显示 Standard Information Display。
- 直方图切换 txt 1373–1374：“Use AB to switch between the brightness histogram and RGB histogram.”（页图是 ▲▼ 图标）。
- Histogram Display / RGB Histogram Display **Not available during movie playback**（txt 1115、1120）。
- Detailed 的 Page 2：正文没有明文说按键；页图有 “Page 2”+▼/▲ 与 ▲▼ 图标 → “▲▼ 翻页”是**读图推断**，实现/文档要标“推断”。

### 1.2 Playback Info Display selection 浮层（印刷 p.14 / PDF p.16）
- 背景仍是 **Standard Information Display 的完整回放画面**（不是黑屏）：照片 + 右上 `1 100-0001`、其下 `AEL RAW` 徽标；底部 `JPEG 1/2000 F2.8 ISO 200 ▣ +0.3`。
- 浮层居中、约屏宽 84%、屏高 17%→54%；深灰盒 + 白细边的横长盒。**标题 1 行 = 当前高亮项的名称**（示例 “Standard Information Display”）；下方 **5 个图标横排**，无逐项文字标签（不是“5 个文字按钮”）。
- 图标依次：① Standard（照片+底栏）② Detailed（左右两栏文字缩略）③ Histogram（亮度山形）④ RGB Histogram（2×2 拼图）⑤ No Information（纯照片）；第 1 个高亮（更亮）。
- 5 个名称原文（txt 1099–1123，按此顺序）：Standard Information Display / Detailed Information Display / Histogram Display / RGB Histogram Display / No Information Display。
- 操作：INFO(G) 进，C/D（◀▶）选，E（OK）确认。

### 1.3 Detailed Information Display：不是“50 个字段一屏”
**50 项 = 3 张图的并集**：Still pictures 第 1 页 **1–38**（38 项）；同一 Detailed 的 **Page 2** = 43–50 + 顶栏回显 1,2,3,5,6,7,8（15 个编号）；**Movies** 第 1 页 **28 项**（含 39–42）。并集恰为 1..50；**没有任何一屏同时出现 50 个**。Detailed 不是围绕回放画面排版（照片只占左上缩略图），也**不是把 50 个英文名印在屏上**：英文名只是编号图图例，屏上主要是图标+数值（+少量缩写/示例串）。
- **Still p1 版式**（页图 `m59_pdf_still_hi2.png`；编号图 `m59_p16_still_map_hi2.png`）：① 顶带：左上缩略图(1，角上2)；右两行：P/SHIFT(3)…100-0001(8) | 9,10,11(+1.0),12；② 右栏：36 上、37 下（7 行“小图标+±0”）；③ 主区 3 行：13 1/2000、14 F2.8、15 SR、18 AF.S、20 AF 大框 / 16 ISO 1600、17 +1.5、19 SPOT / 21 5000K、22 WB G1A1、23 HDR AUTO、24 55.0mm；④ 图标带：25 JPEG、26 24M、27 ★★★、29–35 七个小图标；⑤ 底行：28 sRGB、38 05/05/2015 10:30 AM；底部中央 ▼。
- **Page 2 版式**：1(图+2)、3、5–8 回显；43 0m、44 123°；45 N 36°45.410'、46 W140°02.000'；47 05/05/2015 10:00:00；49 Photographer 示例串 ABCDEFGHIJKLMNOPQRSTUVWXYZ + 48 警告 ⚠ 123456；50 Copyright Holder 同串 + 48 ⚠ 123456；底部 ▼。
- **Movies 与 Still 的差异**（`m59_pdf_movie_hi2.png`、`m59_p16_movie_map_hi2.png`）：无 2、10、11、12、18、20、23、27、28、30–34；3 改为小摄像机图标（无 P/SHIFT）；新增 39 10'10"、40 录音电平（麦克风+AUTO）、41 声音（L/R）、42 30p（接 25 Movie + 26 FHD 后）；29/35 只剩两个 AUTO 图标；示例 1/125、F8.0、ISO 1600、0.0、5000K、G1A1、55.0mm、05/05/2015 10:30 AM。
- **Movies 的 28 个编号**：1,3,4,5,6,7,8,9,13,14,15,16,17,19,21,22,24,25,26,29,35,36,37,38,39,40,41,42。
- **Page 2 的 15 个编号**：1,2,3,5,6,7,8,43,44,45,46,47,48,49,50（48 页图出现两次=两条警告，编号表只算 1 项）。

### 1.4 Histogram Display（印刷 p.15 / PDF p.17；14 字段）
- **Brightness**：照片满屏；顶带 6 AEL RAW、2 RGB（切换指示）、3 protect、4 卡槽 1、5 100-0001；**中部偏下**压着深色直方图面板（白山形，约屏宽 60%、屏高 40%）；底条 7 JPEG、8 1/2000、9 F2.8、10 ISO 200、11 +0.3。
- **RGB**：左侧=上照片、下亮度直方图(1)；右侧=上→下 12 Histogram (R)、13 Histogram (G)、14 Histogram (B)；顶带 6/2/3/4/5 与底条 7–11 同 Brightness。手册灰度印刷 → 实现可用淡红/绿/蓝作宿主区分并标注。
- 示例值（页图）：1/2000、F2.8、ISO 200、+0.3、100-0001、JPEG、AEL RAW、RGB 指示。

## 2. 480×320 可实施近似版式（全部宿主 PIL）

**共识**：底色 (18,18,18)；照片一律**占位**=渐变+斜带+居中 “PLAYBACK IMAGE · placeholder (host drawn · no captured image)”；**数值=手册示例**；每页 caption 双标页 + “宿主绘制/占位/示例值/非固件像素”。

### 2.1 Selection 浮层 `render_pb_select(selected=0)`
| 元素 | 480×320 坐标 | 说明 |
|---|---|---|
| 轻压暗 | 全屏 alpha 黑 70–90 | 手册无整屏压暗，可选 |
| 浮层盒 | (36,92)–(444,218) 408×126 | 深灰 (22,22,22)+白边 2px；圆角 4 |
| 标题 | 中心 (240,112)，Arial Bold 18 | = PB_DISPLAY_MODES[selected]（实测 Standard=251px，放得下） |
| 图标槽 | 5×(56×44)，y=128..172；x=64,138,212,286,360 | 选中：白边 3px+更亮底；其余灰边 |
| 提示行 | 中心 (240,196)，7px DIM | “◀ ▶ 选择 · OK 确认”（宿主加；手册无） |
图标内容：① 照片+底条；② 左缩略+右两栏短线；③ 底部山形柱；④ 2×2（左图，右 3 条柱）；⑤ 纯照片框。

### 2.2 底层 Standard / No Information（m60 最小）
- Standard：占位照片满屏；右上 `1 100-0001`（x≈350–474, y=8）+ `AEL RAW` 两枚小徽标（370–474, y=28–46）；底条 y=272–300：JPEG(8)、1/2000(56)、F2.8(136)、ISO 200(198)、闪光符号+0.3(388–474)。手册 Standard 没有编号表，这是按页图最少元素近似。
- No Information：只有占位照片。m60 用它给选择浮层做背景。

### 2.3 Detailed Still 第 1 页 `render_pb_detail(part=1)`（38 项）
| 区块 (x0,y0–x1,y1) | 字段与示例（手册 p.14 例值） |
|---|---|
| 缩略图 (6,6)–(112,88) | 1 占位缩略图；2 左上角 ↻ 角标 |
| 顶带行1 (116,6)–(378,44) | 3 P+小字 SHIFT(116–150)；4 滤镜图标(154–176)；5 Wi-Fi(182–204)；6 protect(208–230)；7 卡槽小图标(236–250)；8 100-0001 右对齐 376 |
| 顶带行2 y48–88 | 9 驱动图标(116–136)；10 闪光图标(142–164)；11 闪光补偿图标+1.0(170–250)；12 色散校正图标(350–376) |
| 右栏 (384,6)–(474,312) | 36 Custom Image setting (386–472,6–58)；37 Custom Image parameters (386–472,62–312，7×图标+±0) |
| 主区行1 y96–130 | 13 1/2000(8–90)；14 F2.8(100–160)；15 SR 小徽标(168–202)；18 AF.S(208–260)；20 AF 框(268–376,96–158，暗框内 SPOT) |
| 主区行2 y134–164 | 16 ISO 1600(8–96)；17 EV 图标+1.5(100–164)；19 测光图标+SPOT(208–264) |
| 主区行3 y172–206 | 21 5000K(8–84)；22 WB G1A1(94–192)；23 HDR AUTO 徽标(198–270)；24 55.0mm 右对齐 378 |
| 主区行4 y212–252 | 25 JPEG(8–58)；26 24M(64–106)；27 ★★★(112–150)；29–35 七个 24×24 图标(168–376，步长 30) |
| 底行 y262–298 | 28 sRGB(8–56)；38 05/05/2015 10:30 AM(64–316)；▼(240,303) |
| footer y=313 6–7px | host drawn · manual print p.14 (PDF p.16) · example values · not firmware pixels |
主数值 18–20 粗、标签 7–10px；单测按 m56 的做法验 `textlength` 不越界。

### 2.4 Detailed Page 2 `render_pb_detail(part=2)`（43–50）
- 顶带：1 缩略图+2 角标；3 P+SHIFT；5/6/7/8 同 2.3（无 4、9–12、18–20）。
- 右半 (126,8)–(378,86)：43 高度图标+0m 与 44 指南针+123°（上排）；45 N 36°45.410'、46 W140°02.000'（下两行，右对齐 376）。
- (8,92)–(232,130)：47 +05/05/2015 / 10:00:00；(8,140)–(470,176)：49 人物图标+ABCDEFGHIJKLMNOPQRSTUVWXYZ；(8,180)–(180,198)：48 ⚠ 123456；(8,206)–(470,242)：50 © +同串；(8,246)–(180,264)：48 ⚠ 123456；底部 ▼。
- 页切换：4WR 下一页、4WL 上一页（host 替代手册 ▲▼，标推断）。

### 2.5 Histogram `render_pb_hist(kind="bright"|"rgb")`（14 项）
- **Brightness**：顶带 y4–28：6 AEL RAW(168–236)；2 RGB+▲▼ 小字(244–292)；3 protect(296–314)；4 卡槽 1(318–332)；5 100-0001 右对齐 474。直方图面板 (96,136)–(402,266)：深底 (20,20,20)+1px 灰边；基线 y=262；22 根宿主示意柱（非测量，如 10,16,20,15,22,30,46,62,55,38,30,42,60,78,88,64,45,32,24,18,10,6）。底条 y=270–300：7 JPEG(8)、8 1/2000(56)、9 F2.8(134)、10 ISO 200(198)、11 闪光符号+0.3(388–474)。
- **RGB**：顶带 6(8–70)、2 小徽标(200–228)、3/4/5 右(300–474)；左=照片 (8,38)–(232,144) + 1 亮度直方图 (8,150)–(232,266)；右=12 R (240,38)–(472,108)、13 G (240,114)–(472,184)、14 B (240,190)–(472,266)，框内柱用淡红/绿/蓝（手册灰度→颜色是宿主提示），角标 R/G/B；底条同 Brightness。

### 2.6 示例值与诚实清单
- 示例值**全部来自手册图**（p16–17）。Still：1/2000、F2.8、ISO 1600、+1.5、+1.0、5000K、WB G1A1、55.0mm、24M、★★★、sRGB、AF.S、SPOT、HDR AUTO、±0、05/05/2015、10:30 AM、100-0001。Page2：0m、123°、N 36°45.410'、W140°02.000'、05/05/2015 10:00:00、ABC…XYZ、123456。Movies：1/125、F8.0、0.0、10'10"、FHD、Movie、30p。Hist：1/2000、F2.8、ISO 200、+0.3、100-0001。
- **回放照片全是占位**（无拍摄链路/无已拍图）；不是手册照片，也不是真照片。
- **图标为自绘近似**：4/5/6/9/10/12/15/18/19/23/29–35/36/37（7 参数行）/40/41 的具体形状不可从 103×61px 页图确认；只声称“该位置有该字段的近似图标”。
- **不画/画不出**：37 的 7 个参数名（手册只有总称，屏上 7 行图标+±0）→ 只画通用 icon+±0；#48 的 123456 含义未说明 → 原样示例串；照片内容/真实操作引导不画；P 下的 SHIFT 小字 50 项图例未单列（读图见），可原样画并标读图。
- **不是 50 项同屏**：m61 的 Still 两页=46 项（1–38+43–50）；39–42 只在 Movies。caption/文档不得写“一屏 50 字段”。
- 全部**非固件像素/非真机截图**；纯 PIL，不 import machine/unicorn（cheap 只读基线）。

## 3. 入口与交互（宿主演示；不声称真机按键）

**事实**：真机 Playback = Playback button (3)（p.9；再按回拍摄模式）；之后 INFO(G) 开选择、C/D 选、E 确认。现有键条=6 直读+ LIVE（7 键，2 行），**没有 3/INFO/OK/C-D**；固件 6 直读里无 Playback；DISP(0x8F)↔INFO(0x05) 未实机证实（m44/m47）。

**推荐 11 键 2 行**：`REALSCREEN_KEY_ORDER = KEY_ORDER + ("LIVE","PLAY","4WL","4WR","4WOK")`；grid_rects 仍 cols=min(11,6)=6 → 2 行（key_box 仍 640×132；cell 99×57；x=6+105·i，y=6/69）。
- 行1：AF | S1 半按 | S2 全按 | DISP | MENU | KEY91；行2：LIVE | PLAY* | 4WL ◀ | 4WR ▶ | 4WOK(OK) | 空。
- **PLAY***：新**宿主演示键**（建议显示 PLAY*，caption 注“宿主演示键，非真机 Playback(3)”）。**不要**放入 MATRIX_LABELS/DIRECT_KEY_MODES → 自然走 `app._on_direct_without_fold` → handle_key("PLAY")，不碰固件状态。只做进出 Playback。
- **4WL/4WR/4WOK**：固件矩阵键名（m46 已用于 --fwmenu；方向语义是手册提示、未实机核实），走现有 bridge.tap_matrix → _on_matrix_tap → handle_key；宿主语义=◀/▶/OK。
- **LIVE**：Live View 进出照旧；**Playback 内忽略（False）**，避免双栈；要回 Live 先 PLAY 退出（从 liveview 进入则回 liveview）。
- **Playback 内 DISP/KEY8F = 打开/取消 selection 浮层**（宿主演示手册 INFO(G)；DISP↔INFO 未证实）。非 Playback 保持原三态循环 status→panel→select→status。
- 浮层内：4WL/4WR 移高亮（title 随变、循环）；4WOK 确认 → 0 pb_std、1 pb_detail（m60 stub / m61 实现）、2 pb_hist、3 pb_hist_rgb、4 pb_none；DISP 无改关闭；PLAY 直接退出整组。
- 非浮层 Playback：4WL/4WR = Brightness↔RGB 切换 / Detailed 翻页（手册 ▲▼ 的宿主快捷键）；4WOK 无动作；DISP 开浮层；PLAY 退出。
- **回 Status**：PLAY 记 `_before_playback`（对称 _before_live），再按回进入前页；从 status 进就直接回 Status，之后 DISP 三态原样。**不要**在 Playback 里按 DISP 求回 Status（会开浮层）。
- 退路（不引矩阵键）：**8 键**=6+LIVE+PLAY，Playback 内 DISP 直接顺序切 5 类型，浮层只作一帧显示（m49 风格，不选）；丢 C/D/E 与独立切直方图，**不推荐**。

## 4. v19.0 分阶段切片（建议）

### m60 — Playback 入口 + selection 浮层 + Histogram（+ Standard/NoInfo）
**改**：`k3ii/ui/realscreen.py`（PB_DISPLAY_MODES 5、PB_HIST_ITEMS 14、PB_HIST_EXAMPLE、CAPTION_PB_*、render_pb_standard/pb_select/pb_hist/pb_none、RealStatusSource 新 page/_before_playback/pb_sel_idx/CAPTIONS/SOURCES/handle_key、_demo）；`k3ii/ui/keylabels.py`（11 键；PLAY* 标签）；`k3ii/ui/app.py`（仅 PLAY* 标签）；`run_ui.py`（help/mode 文案；11 键）；`tests/test_ui_realscreen.py`；`tests/test_ui_matrix_keys.py`（改旧 `REALSCREEN_KEY_ORDER == KEY_ORDER+("LIVE",)` 断言）。
**断言（约 10–14 条）**：① 5 名称元组全等；PB_HIST_ITEMS 14 原文全等。② status→PLAY→pb_std；再 PLAY→回；从 panel/select 进→回原页；LIVE 在 playback 内 False；非 playback 的 DISP 三态旧测试全绿。③ KEY8F→pb_select，options==5、selected==0、select_implemented True；4WR→1；4WOK 于 1→pb_detail_stub（caption/明细标“m61 未实现”，detail_implemented False）；4WOK 于 2→pb_hist、3→pb_hist_rgb、4→pb_none；DISP 关浮层；PLAY 从浮层退出。④ 每页 480×320 RGB、两次渲染同字节、非空；render_pb_select(0)≠(1)；hist bright≠rgb。⑤ caption/source 双标：selection/stub 印刷 p.14/PDF p.16，hist 印刷 p.15/PDF p.17，含 宿主绘制/占位/手册示例/非固件像素；info.example_values True、playback_image_placeholder True。⑥ 键条：REALSCREEN_KEY_ORDER 11 元组；grid_rects(11,…,6) 恰 2 行；PLAY not in MATRIX_LABELS；4WL/4WR/4WOK 在 MATRIX_LABELS；run_ui 含新 key_order/help；旧 11 键断言更新。

### m61 — Detailed Still 第 1 页 + Page 2（46 项）
**改**：realscreen.py 加 DETAILED_ITEMS(50 原文 golden)、DETAILED_STILL_P1_IDS(1–38)、DETAILED_PAGE2_IDS(43–50)、DETAILED_MOVIE_IDS(28 编号)、render_pb_detail(part=1|2)、pb_detail 真页替换 stub、4WR→page2 / 4WL→page1；info fields_drawn=46、fields_total=50；caption 双标。
**断言**：len(DETAILED_ITEMS)==50 且全等原文；三组编号并集==set(1..50)、互斥（page2 回显单列）；still==1..38、page2==43..50；page1 渲染非空且含 1/2000 等；4WR/4WL 翻页、info page 变；page2 含 0m/123°/N…/W…；fields_drawn==46；caption 写 Still；39–42 不在 still。**不实现 Movies、不宣称 50 项完成**。

### m62 — Movies 变体 + 39–42（并集 50）
**改**：render_pb_detail_movie()（28 字段，差异见 §1.3）；DETAILED_MOVIE_IDS golden；并集测试；宿主动作 **KEY91 在 Detailed 页切 Still/Movies 示例**（非真机：真机按媒体类型自动）；caption 标 “host sample toggle”。不想加 KEY91 就只开 renderer 入口+测试（较小但界面看不到）。
**断言**：Movies 28 编号全等且 ⊆1..50；并集==50；10'10"/1/125/F8.0/0.0/30p/FHD/Movie 存在；无 2,10,11,12,18,20,23,27,28,30–34；KEY91 仅 detail 页切换；退出再进重置。
**收尾**：文档把路线 A 由“四屏”改“四屏 + Playback 组”；_demo 生成新 PNG；逐项列近似/未画。

## 5. 精确字段原文（txt 1099–1456 核对；去页码）与 m47 差异

| # | 原文 | # | 原文 |
|---|---|---|---|
| 1 | Captured image | 26 | JPEG Recorded Pixels/Movie Recorded Pixels |
| 2 | Rotation information | 27 | JPEG Quality |
| 3 | Exposure Mode | 28 | Color Space |
| 4 | Digital Filter | 29 | Highlight Correction |
| 5 | Transferred via wireless LAN | 30 | Shadow Correction |
| 6 | Protect setting | 31 | Distortion Correction |
| 7 | Card slot number in use | 32 | Peripheral Illumination Correction |
| 8 | Folder number-File number | 33 | Lateral Chromatic Aberration Adjustment |
| 9 | Drive Mode | 34 | Diffraction Correction |
| 10 | Flash Mode | 35 | Color Fringe Correction |
| 11 | Flash Exposure Compensation | 36 | Custom Image setting |
| 12 | Color Moiré Correction | 37 | Custom Image parameters |
| 13 | Shutter speed | 38 | Shooting date and time |
| 14 | Aperture value | 39 | Length of time of the recorded movie |
| 15 | Shake Reduction/Horizon Correction/Movie SR | 40 | Recording Sound Level |
| 16 | Sensitivity | 41 | Sound |
| 17 | EV Compensation | 42 | Framerate |
| 18 | Focus Method | 43 | Altitude |
| 19 | AE Metering | 44 | Lens direction |
| 20 | Focusing area (AF point) | 45 | Latitude |
| 21 | White Balance | 46 | Longitude |
| 22 | White Balance fine-tuning | 47 | Universal Coordinated Time |
| 23 | HDR Capture/Pixel Shift Resolution/AA Filter Simulator | 48 | Tampered image warning |
| 24 | Lens focal length | 49 | Photographer |
| 25 | File Format | 50 | Copyright Holder |

**与 m47 摘要的差异（核对结果）**：逐项归一化（去页码/并空白/并 `/` 与断行）diff：**50/50 一致，0 处抄错**，可沿用其名。但 m47 §2.3 需补 4 点：① “50 字段”是 Still p1 38 + Movies 28 + Page2 15 的并集（不是一屏；单屏最多 38）——m47 未说；② 浮层标题是**随高亮变化的选项名**，m47 只写“示例”；③ 例值遗漏：+1.0、G1A1、0.0、1/125、F8.0、FHD、30p、Movie 及 Page2 串（0m、123°、N…、W…、10:00:00、ABC…、123456）、AEL RAW/RGB 徽标；④ m47 引的 “AB/CD” 是 txt 图标抽字（页图是 ▲▼/◀▶），不能当键名。另原文断行“fine-\ntuning”拼为 fine-tuning；“HDR Capture (p.59)/Pixel Shift Resolution (p.60)/AA Filter Simulator (p.61)”页码已去；“Shake Reduction/ Horizon Correction/ Movie SR”并斜线空格。
**Histogram 14 原文（txt 1457–1486；与 m47 一致）**：1 Histogram (Brightness)；2 Switch RGB histogram/Brightness histogram；3 Protect setting；4 Card slot number in use；5 Folder number-File number；6 Save RAW Data；7 File Format；8 Shutter speed；9 Aperture value；10 Sensitivity；11 EV Compensation；12 Histogram (R)；13 Histogram (G)；14 Histogram (B)。
**5 模式原文**：Standard Information Display；Detailed Information Display；Histogram Display；RGB Histogram Display；No Information Display（说明句 txt 1103–1123 略，均为“Captured image … displayed”，其中 Histogram/RGB 各带 “Not available during movie playback.”）。

## 6. 本次生成的查看图（均在 `_analysis/refs/`，gitignored）

m59_pdf_p16_260.png / m59_pdf_p17_260.png（整页 260dpi）；m59_pdf_selection_hi2.png；m59_pdf_still_hi2.png；m59_pdf_movie_hi2.png；m59_pdf_page2_hi.png；m59_pdf_hist_bright_hi.png；m59_pdf_hist_rgb_hi.png；m59_p16_still_map_hi2.png；m59_p16_movie_map_hi2.png；m59_p16_page2_map_hi2.png；m59_p16_selection_icons_hi.png；m59_p16_still_screen_hi2.png；m59_p16_movie_screen_hi2.png；m59_p16_page2_screen_hi2.png；m59_p17_bright_hi2.png；m59_p17_rgb_hi2.png；m59_p16_top_hi.png；m59_p16_right_hi.png；m59_p17_right_hi.png