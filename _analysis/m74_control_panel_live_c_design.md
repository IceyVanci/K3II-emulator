# m74：Control Panel 的 Live View 与 C 模式两套近似版式设计（v21，只读）

- 时点：Get-Date 2026-12-18 18:44:08 +08:00 起；本文件写于约 19:1x；HEAD 513a84f。仅写本文件；未改代码/测试，未跑 tests；临时裁剪只在 $env:TEMP（§6）。
- 依据：_analysis/refs/pages/p14.png（PDF p.14 / 印刷 p.12）；TEMP 高倍裁剪 m74_LV_screen / LV_overlay / C_screen / C_overlay / LV_rows / C_rows / LV_head / C_head；_analysis/m47_routea_manual_next.md §3.4；_analysis/m71_control_panel_design.md；_analysis/m73_control_panel_a.md；k3ii/ui/realscreen.py 的 PANEL_A_* / render_panel(445–565) / RealStatusSource(1242–1449)；tests/test_ui_realscreen.py（52–76, 133–152, 206–232, 353–477, 579–590）；k3ii/ui/keylabels.py（REALSCREEN_KEY_ORDER）。
- 性质：**纸面设计**（坐标/文案/验收方案），不是已实现渲染。所有值为 p.14 页图 OCR 级读数；图标为剪影近似。

## 0. 结论

1. **两屏**：Live View 面板（p.14 中图）与 C 模式面板（p.14 下图），均 480×320、纯 PIL、沿用 Status/A 的色板/字体/圆角。
   - **Live View 面板（variant LV）**：**24/28** 字段（同 A：1–22,27,28；不画 23–26）；与 A **同 rect 布局**，仅 **#16/#17 内容不同**（AF 模式→人脸/Contrast AF 图标；Focusing area→PEAK OFF）。
   - **C 模式面板（variant C）**：**20/28** 字段（1,2,3,4,6,7,8,9,15,16,17,18,20,21,23,24,25,26,27,28）；**不画 5,10,11,12,13,14,19,22**；**没有宽值行**，3 行×5 列（第 3 行第 5 格留空，无框），底行 27/28；#23 选中高亮（推断）。
   - 三态合计覆盖全 28 字段（A/LV 24 + C 20，并集 28；分模式并集，**不是任一屏 28/28**）。
2. **切换触发（建议）**：**只在 page=="panel" 时用现有矩阵键 4WL/4WR 循环变体 A→LV→C→A（4WR 前进，4WL 后退）**。不新增键/不改键条/不改 PAGE_ORDER；page 仍为 "panel"；离开 panel（DISP/LIVE/PLAY）时变体归 A。见 §1。
3. **最小可用**：只加两个 render + 一个 substate；估 **LV ~0.75–1.25h，C ~1–1.5h** 增量；含测试/文档/预览总计约 **2.5–3.75h**（可先 LV 单独交）。风险主要在扫描读图/#23 高亮推断/图标近似，不在代码。见 §5。

## 1. 范围、切换触发与状态机

### 1.1 范围
- 做：render_panel_lv()（LV，24 字段）与 render_panel_c()（C，20 字段）；RealStatusSource 增加 panel 变体子状态；对应 caption/info/测试/文档/预览。
- 不做：不改 PANEL_ITEMS 28 原文；不改 A 屏既有像素/文本（render_panel() 仍默认 A 且输出逐字节不变）；不改 DISP 三态/DISP↔select；不改 Playback 组；不改 Status/Live View 页/select 页；不新增真机语义（4WL/4WR 切变体是**宿主演示**，不是手册操作）。手册里三种面板由拍摄状态（取景器/A 模式、Live View、C 模式拨盘）决定，模拟器没有该状态，故用宿主键演示——文案必须写明。
- **不假称**：A 24/28、LV 24/28、C 20/28；无一是「28/28 在屏」；不是像素级/固件像素。

### 1.2 推荐触发：panel 页内 4WL/4WR（现有键）
- 现状（keylabels.py:40；realscreen.py:1417–1449）：--realscreen 键条 11 键 = AF/S1/S2/KEY8F/KEY90/KEY91 + LIVE + PLAY + 4WL/4WR/4WOK。非 Playback 时 4WL/4WR 目前一律返回 False。Playback 内 4WL/4WR 已用于浮层移高亮/翻页/切直方图；**page=="panel" 时它们空闲**。
- 方案：
  - 常量 `PANEL_VARIANTS = ("A", "LV", "C")`；实例 `self.panel_variant = "A"`。
  - handle_key 顶部：若 page=="panel" 且 name in ("4WL","4WR")：`i = PANEL_VARIANTS.index(self.panel_variant); self.panel_variant = PANEL_VARIANTS[(i + (1 if name=="4WR" else -1)) % 3]; self.caption = PANEL_CAPTIONS[self.panel_variant]; return True`。→ 4WR: A→LV→C→A；4WL: A→C→LV→A。
  - 离开 panel 时复位 A：KEY8F 从 panel→select 前、LIVE 从 panel→liveview 前、PLAY 从 panel→pb_std 前，各把 `panel_variant="A"`（caption 由现有 page 切换逻辑重设）。重入 panel（status→DISP 或从 liveview/Playback 回 panel）必为 A、caption==CAPTION_PANEL。这样 CAPTIONS["panel"] 仍是 A 文案，不产生「非 A 图 + A caption」的错位。
  - 4WL/4WR 在 status/select/liveview 仍 False（现有 test_disp… 在 status 断言不动作）；Playback 分支在 panel 之前处理，原语义不变；KEY91/KEY90/4WOK 在 panel 仍 no-op。
  - 4WL/4WR 在 app 侧是 MATRIX_LABELS（走固件矩阵采样/折叠，同 Playback 现有演示），不新增按键/键条/run_ui/InputBridge 改动。可测：handle_key 纯状态 + info。
- 未选备选：
  - KEY91 单键循环：也可行（当前仅 pb_detail 用），但键名对用户无意义、需要 caption 解释；4WL/4WR 左右方向更直观且是两键。
  - 复用 LIVE：**不行**——LIVE 现在从 panel 进入 liveview 页（m50 测试），改义会破坏现有行为/测试；liveview 页的 KEY8F 仍应保持 no-op。
  - 新增宿主演示键（PANEL 等）：要改 REALSCREEN_KEY_ORDER/keylabels/app/run_ui/键条布局/测试，侵入大、收益低，不采用。
  - 在 Control Panel 页用 KEY8F 长按/组合：无长按设施、状态机复杂，不采用。

### 1.3 info（capture 返回）建议
- `info["page"]` 仍为 "panel"；新增 `info["panel_variant"]` ∈ {"A","LV","C"}；`info["fields_drawn"]` = 24 / 24 / 20；`info["fields_total"]` = 28；`info["variant_key"]` = "4WL/4WR (host demo)"；保留 example_values=True、source 双标。
- A 时可选不加 fields_drawn（保持旧 info 兼容）；若加，现有测试只读 page/example_values，可兼容。LV/C 必须给 fields_drawn，防谎报。

## 2. 两屏字段/值/图标表（编号、原文、值、图标、来源/推断）

### 2.1 Live View 面板（p.14 中图；标题 "When shooting with Live View"）
基础：同 A 屏 24 字段与坐标（PANEL_A_FIELD_RECTS / PANEL_A_IDS / PANEL_A_OMITTED_IDS=(23,24,25,26)），**#5 ISO AUTO Setting 值行选中高亮**。

| # | 字段原文（PANEL_ITEMS[i-1]） | 画面值/文字（页图） | 图标/图元 | 来源/推断 |
|---|---|---|---|---|
| 1 | Function name | ISO AUTO Setting 19px | — | 页图可读 |
| 2 | Setting | Adjustment Range 19px | — | 页图可读 |
| 3 | Card slot number | 徽标 1 / 2 | 方框徽标；第一行 ▶ 三角（语义未知） | 页图可读 |
| 4 | Number of recordable still pictures/Movie recordable time | 12345 ×2 行 | 16px 右对齐 | 页图可读 |
| 5 | ISO AUTO Setting（选中） | 100-3200；小字 ISO/AUTO | **2px TEXT 边+亮底 (40,40,40)**；右端 ∨ | 页图可读 |
| 6 | Highlight Correction | AUTO | 菱形 | 值可读，图标近似 |
| 7 | Shadow Correction | AUTO | 圆拱/山形 | 值可读，图标近似 |
| 8 | Digital Filter | OFF | 同心/叠环（沿用 A 近似；LV 图只可辨剪影） | 值可读，图标近似 |
| 9 | HDR Capture | HDR / OFF 两行 | — | 页图可读 |
| 10 | Pixel Shift Resolution | OFF | 3×3 方块 | 值可读；LV 图偏小，沿用 A 近似 |
| 11 | High-ISO NR | ISONR / AUTO 两行 | — | 页图（OCR 级） |
| 12 | Slow Shutter Speed NR | NR / AUTO 两行 | 小钟圆 | 值可读，图标近似 |
| 13 | Distortion Correction | OFF | 3×3 点阵 | 值可读，图标近似 |
| 14 | Peripheral Illumination Correction | OFF | 小方框 | 值可读，图标近似 |
| 15 | AF Assist Light | ON | 四芒星 | 值可读，图标近似 |
| 16 | AF Mode/Contrast AF | **无文字** | **人脸 + 取景角括**（Contrast AF/Face Detection 图形；替换 A 的 "AF.S"） | 页图可见（形状近似） |
| 17 | Focusing area (AF point)/Focus Peaking | **PEAK / OFF 两行** | 无黑底靶框（替换 A 的靶点） | 页图可读 |
| 18 | Memory Card Options | 无文字 | 箭头 + [1]/[2] 两徽标 | 页图可见 |
| 19 | File Format | JPEG | — | 页图可读 |
| 20 | JPEG Recorded Pixels…/Movie Recorded Pixels | L + 3★（竖排） | 大 L + 3 星（星=质量推断） | 页图可读 |
| 21 | Shake Reduction/Movie SR | SR + ON | 手形以 SR 文字近似 | 值可读，手形近似 |
| 22 | AA Filter Simulator | OFF | 斜线阴影框 | 值可读，图标近似 |
| 27 | Current date and time | 05/05/2015  10:30 AM 20px | — | 页图可读 |
| 28 | Destination | **LV 图右端看不出** | 建议与 A 一样借 C 图箭头占位，标 inferred（或留空记未见值） | **推断/借用** |
| — | 23–26（Exposure Setting/Recording Sound Level/Playback Sound Volume/Framerate） | — | **不画**（属 C 模式） | p.14 LV 覆层无 23–26 |

### 2.2 C 模式面板（p.14 下图；标题 "C mode"）
**20/28** 字段，**不画 5,10,11,12,13,14,19,22**（p.14 C 编号覆层只标 1,2,3,4,6,7,8,9,15,16,17,18,20,21,23,24,25,26,27,28）。无宽值行（没有 #5 的 100-3200 行）。#23 选中高亮（**推断**，见 §5）。

| # | 字段原文（PANEL_ITEMS[i-1]） | 画面值/文字（页图） | 图标/图元 | 来源/推断 |
|---|---|---|---|---|
| 1 | Function name | Exposure Setting 19px | — | 页图可读 |
| 2 | Setting | Program AE 19px | — | 页图可读 |
| 3 | Card slot number | 徽标 1 / 2 | 方框徽标 + 第一行 ▶ 三角 | 页图可读 |
| 4 | Number of recordable still pictures/Movie recordable time | 1:23'45" ×2 行 | 16px 右对齐，movie recordable time 示例 | 页图可读 |
| 23 | Exposure Setting | P（Program AE 的 P）；**选中高亮（推断）** | 胶片摄影机图标（双圆盘+机身）+ ∨；2px TEXT 边+亮底 | 值/图可读；高亮属推断 |
| 6 | Highlight Correction | AUTO | 菱形 | 值可读，图标近似 |
| 7 | Shadow Correction | AUTO | 圆拱/山形 | 值可读，图标近似 |
| 8 | Digital Filter | OFF | 同心环（同 A 近似） | 值可读，图标近似 |
| 9 | HDR Capture | HDR / OFF 两行 | — | 页图可读 |
| 16 | AF Mode/Contrast AF | 无文字 | 人脸+取景角括（同 LV #16） | 页图可见（近似） |
| 17 | Focusing area (AF point)/Focus Peaking | PEAK / OFF 两行 | 无靶框 | 页图可读 |
| 15 | AF Assist Light | ON | 四芒星 | 值可读，图标近似 |
| 24 | Recording Sound Level | 10 | 麦克风图标（话筒+支架弧） | 值可读；单位未标 |
| 25 | Playback Sound Volume | 10 | 耳机图标（头梁弧+耳罩） | 值可读；单位未标 |
| 18 | Memory Card Options | 无文字 | 箭头 + **仅 [1]** 一枚徽标（C 图无 2） | 页图可见 |
| 20 | JPEG Recorded Pixels and Quality Level/Movie Recorded Pixels | FHD | 圆角细框 + FHD（movie pixels 值） | 页图可读 |
| 26 | Framerate | 30p | — | 页图可读 |
| 21 | Shake Reduction/Movie SR | SR + ON | 手形以 SR 文字近似 | 值可读，手形近似 |
| 27 | Current date and time | 05/05/2015  10:30 AM 20px | — | 页图可读 |
| 28 | Destination | 无文字 | **飞机图标 ✈**（机身+机翼+尾翼；C 图右端日期后可见） | 页图可见（形状近似） |
| — | 5,10,11,12,13,14,19,22 | — | **不画** | p.14 C 覆层无这些号；19 不以另一位置出现，FHD 归 #20 |

- C 的 #24/#25 数值只读作 "10"，不写单位；#18 只有 1 个徽标（与 A/LV 的 [1]/[2] 不同）；#20 "FHD" 是 #20 的 Movie Recorded Pixels（不是 #19 File Format；C 覆层无 19）。
- C 的 #23 的 P 与 #2 "Program AE" 都出现：页图 header 是 Exposure Setting/Program AE，网格首格是摄影机图标+P。

## 3. 480×320 坐标级版式

### 3.1 共用骨架 / 风格
- W,H=480,320；同 A 色板 BG(15,15,15)/PANEL(26,26,26)/EDGE(92,92,92)/TEXT(240,240,240)/DIM(170,170,170)；选中底 (40,40,40)。_font/_text/_box（普通 radius=4、EDGE 1px；选中 radius=4、TEXT 2px）。无新字体/素材/颜色。
- 列：x = 10,103,196,289,382（宽 88，gap 5，右缘 470）；安全框 (10,4)-(470,304)；四外圈 (0..9 / 471..479 / 0..3 / 305..319) 保持 BG。
- 共用 header：外框 (10,4,470,60)；#1 文本 (14,6,310,30)，#2 (14,30,310,56)，#3 (332,6,370,56)（▶ 三角 (332,17)-(344,21)-(332,25)；徽标 1 (346,8)-(368,28)、2 (346,32)-(368,52)），#4 (372,6,469,56)（anchor ra @(466,8)/(466,32) 16px）。
- 底行：27 (10,266,377,304)（日期 @(16,279) lm 20px）；28 (382,266,470,304)。

### 3.2 Live View 面板坐标
- **PANEL_LV_FIELD_RECTS = PANEL_A_FIELD_RECTS（完全同表；24 项；#5=(10,64,284,106) 选中，TEXT 2px+底(40,40,40)）。** 其余 8–15、18–22 的图元与 A 相同（沿用 m73 render_panel 的绘制；#8/#10/#13 小图标 LV 图只可辨剪影，复用近似）。
- 仅覆盖 #16/#17 两格（其余照 A）：
  - **#16** (289,162,377,210)：去除 A 的 "AF.S" 文字；改画人脸+角括图标，建议图标区 (306,170)-(360,202)，中心 (333,186)：四角 L 括（线宽 2，DIM/TEXT），脸椭圆 (321,175)-(345,199) 1px，双眼点 (328,183)/(338,183)，笑弧 arc(324,181,342,197) 20–160°。替代旧 _text((302,185),"AF.S",17)。
  - **#17** (382,162,470,210)：去除 A 黑底框/白方点；改两行文本，中心 x=426：PEAK 9px DIM anchor="ma" @(426,170)；OFF 12px TEXT anchor="ma" @(426,183)。
- #28：同 A 的推断箭头占位（线 (414,285)-(445,285)+头），标 inferred（或按 m73 保持不动）。
- ink guard 框 = PANEL_A_FIELD_RECTS 内缩 3px（24 条）；#16/#17 的 floor 必须实现后实测（LV #16 为纯图形、#17 文字，量级预计与 A 的 #10/#11 类似）。

### 3.3 C 模式面板坐标
行 y：row1 = 64..112，row2 = 116..164，row3 = 168..216（高 48，gap 4）；行 3 后 216..266 留空；底行 266..304。列 x 同 A（10,103,196,289,382；宽 88）。

    10     103    196    289    382      470
    ┌──────────── 共用 header (10,4,470,60)：Exposure Setting / Program AE  ▶[1]1:23'45" / [2]1:23'45" ┐
64  │[23 P  ]│[6 AUTO]│[7 AUTO]│[8 OFF]│[9 HDR OFF]│   ← 23 选中高亮(TEXT 2px+亮底)，推断
116 │[16 人脸]│[17 PEAK/OFF]│[15 ON]│[24 麦 10]│[25 耳机 10]│
168 │[18 →1]│[20 FHD]│[26 30p]│[21 SR ON]│ (第5列空，无框) │
216 └────────── 216..266 空白带 ──────────┘
266 │ 27 05/05/2015  10:30 AM (10,266)-(377,304) │ 28 ✈ (382,266)-(470,304) │
304 └────────────────────────────────────────────────────────────┘

**PANEL_C_FIELD_RECTS（20 项）**：
    PANEL_C_FIELD_RECTS = {
      1:(14,6,310,30), 2:(14,30,310,56), 3:(332,6,370,56), 4:(372,6,469,56),
      23:(10,64,98,112), 6:(103,64,191,112), 7:(196,64,284,112), 8:(289,64,377,112), 9:(382,64,470,112),
      16:(10,116,98,164), 17:(103,116,191,164), 15:(196,116,284,164), 24:(289,116,377,164), 25:(382,116,470,164),
      18:(10,168,98,216), 20:(103,168,191,216), 26:(196,168,284,216), 21:(289,168,377,216),
      27:(10,266,377,304), 28:(382,266,470,304),
    }

C 字段内容/坐标（未列图元为近似，bbox 为建议；均在对应 rect 内）：
| # | rect | 文本（字号/锚/坐标） | 图元/bbox |
|---|---|---|---|
| 23 | (10,64,98,112) 选中 | P 22px lm @(56,88) | 摄影机图标区 (22,76)-(50,104)：双圆盘 (26,78)-(36,88)/(36,78)-(46,88)、机身矩形 (24,88)-(48,104)；∨ 线 (82,88)-(86,94)-(90,88) |
| 6 | (103,64,191,112) | AUTO 11 lm @(145,84) | 菱形中心 (118,85)：(118,74)-(130,85)-(118,96)-(106,85) |
| 7 | (196,64,284,112) | AUTO 11 lm @(237,84) | 圆拱弧 (205,74)-(229,104) 180–360° + 底线 (205,104)-(229,104) |
| 8 | (289,64,377,112) | OFF 12 lm @(319,88) | 同心圆 (295,78)-(313,96) + (300,83)-(308,91) |
| 9 | (382,64,470,112) | HDR 9 DIM ma @(426,72)；OFF 12 TEXT ma @(426,85) | — |
| 16 | (10,116,98,164) | 无文字 | 人脸+角括图标区 (27,124)-(81,158)，中心 (54,140)（同 §3.2 造型按 x0=10,y0=116 平移） |
| 17 | (103,116,191,164) | PEAK 9 DIM ma @(147,124)；OFF 12 TEXT ma @(147,137) | — |
| 15 | (196,116,284,164) | ON 12 lm @(239,140) | 四芒星 @(215,140) r=8 |
| 24 | (289,116,377,164) | 10 17 lm @(326,140) | 麦克风图标区 (297,126)-(316,154)：话筒胶囊 (302,128)-(312,146)、支架弧/底横线 |
| 25 | (382,116,470,164) | 10 17 lm @(430,140) | 耳机图标区 (395,126)-(422,154)：头梁弧 (396,130)-(420,154) 180–360°、左右耳罩小矩形/圆角 |
| 18 | (10,168,98,216) | 徽标内 1 10px mm @(45,182) | 箭头线 (15,189)-(28,189)+头 (28,185)-(32,189)-(28,193)；仅单徽标 (35,173)-(55,192) |
| 20 | (103,168,191,216) | FHD 17 mm @(143,190)（白框内） | 细圆角框 (114,180)-(172,200)，outline TEXT 1px |
| 26 | (196,168,284,216) | 30p 17 lm @(206,190) | — |
| 21 | (289,168,377,216) | SR 13 lm @(300,190)；ON 9 lm @(325,191) | 手形以 SR 文字近似（同 A） |
| 27 | (10,266,377,304) | 05/05/2015  10:30 AM 20 lm @(16,279) | — |
| 28 | (382,266,470,304) | 无文字 | 飞机图标区 (408,276)-(446,296)，中心 (426,286)：机身横线、后掠翼/尾翼线（近似 ✈） |

- 所有其他 header 内容同 A：#1/#2 x=16,y=8/31；#3/#4 同 §3.1；但 #4 文本为 1:23'45"（16px ra @(466,8)/(466,32)）。
- 选中 #23 用与 A #5 相同 _box 参数（fill (40,40,40), outline TEXT, width 2, radius 4）；其他 19 格 fill PANEL, outline EDGE。
- **试宽（Arial Bold；实测值，仅设计预算）**：Exposure Setting 19=159 < 294；Program AE 19=111；1:23'45" 16=62（466-62=404 > 368 badge）；FHD 17=34 < 约 58；30p 17=28；10 17=18；PEAK 9=26；OFF 12=23。均在分配宽度内。

### 3.4 常量骨架（建议命名；A 不动）
    PANEL_VARIANTS = ("A", "LV", "C")
    PANEL_CAPTIONS = {"A": CAPTION_PANEL, "LV": CAPTION_PANEL_LV, "C": CAPTION_PANEL_C}
    PANEL_LV_IDS = PANEL_A_IDS                              # 24
    PANEL_LV_OMITTED_IDS = PANEL_A_OMITTED_IDS              # (23,24,25,26)
    PANEL_LV_SELECTED_ID = 5
    PANEL_LV_FIELD_RECTS = PANEL_A_FIELD_RECTS              # 同坐标
    PANEL_C_IDS = (1,2,3,4,6,7,8,9,15,16,17,18,20,21,23,24,25,26,27,28)  # 20
    PANEL_C_OMITTED_IDS = (5,10,11,12,13,14,19,22)          # 8
    PANEL_C_SELECTED_ID = 23                                 # 推断
    PANEL_C_FIELD_RECTS = { ... §3.3 ... }
    def render_panel_lv(width=W, height=H): ...   # A 同布局，覆盖 #16/#17
    def render_panel_c(width=W, height=H): ...
    # RealStatusSource: self.panel_variant="A"; _render("panel") 按变体分派 → render_panel / render_panel_lv / render_panel_c

## 4. caption / 状态机 / 验收测试 / golden / guard

### 4.1 captions（诚实边界；双标「印刷 p.12（PDF p.14）」）
- CAPTION_PANEL（A，保持已有）：... 24/28 ... 23–26 属 C 模式 ...（m73 已写；可不变）。
- 新 CAPTION_PANEL_LV（建议）：
  「背屏：K-3 II 控制面板（Live View 拍摄）· 按官方手册 印刷 p.12（PDF p.14）Live View 面板近似复刻（宿主绘制 · 24/28 字段；23–26 未画 · 4WL/4WR 切变体为宿主演示 · 数值为手册示例 · 非固件像素）」
- 新 CAPTION_PANEL_C（建议）：
  「背屏：K-3 II 控制面板（C 模式）· 按官方手册 印刷 p.12（PDF p.14）C 模式面板近似复刻（宿主绘制 · 20/28 字段；不画 5/10–14/19/22 · 4WL/4WR 切变体为宿主演示 · 数值为手册示例 · 非固件像素）」
- 注意 "Live View" 此处是控制面板变体，不是 page=="liveview" 的 Live View 画面；文案用「Live View 拍摄面板」区分。
- 若需可发现性：run_ui --realscreen help/mode 行、README §0.5.2 补一句「panel 页 4WL/4WR 循环 A/LV/C（宿主演示）」；不动历史报告。

### 4.2 状态机断言（新增测试；不改既有断言）
- 初始 page=="status"；DISP → page=="panel", panel_variant=="A", caption==CAPTION_PANEL；DISP → select（variant 归 A）→ status。
- panel 内：4WR→LV（caption==CAPTION_PANEL_LV, info["page"]=="panel", info["panel_variant"]=="LV", info["fields_drawn"]==24）；4WR→C（caption_C, fields_drawn==20）；4WR→A；4WL 反向 A→C→LV→A。4WL/4WR 都必须返回 True。
- 复位：panel variant=LV 时 KEY8F → page=select/caption CAPTION_SELECT（variant A）；回到 panel 时 variant A。panel variant=C 时 LIVE→liveview（返回 LIVE→panel，variant A/caption CAPTION_PANEL）；PLAY→pb_std（PLAY 回 panel，variant A/caption CAPTION_PANEL）。
- 非 panel 不变：status/select/liveview 上 4WL/4WR False（现有 status 已测；补 liveview/select 可）；Playback 内原 4WL/4WR 语义不变（现有测试）；panel 上 KEY91/KEY90/4WOK/AF/S1/S2/KEY8F 除三态/复位外 no-op（KEY8F 走三态）。
- 渲染分派：capture 后 info["source"]=="manual 印刷 p.12 (PDF p.14)"、info["example_values"] is True；LV/C 均 480×320 RGB、确定性（两次 tobytes 同）、互不相同且与 A 不同。
- A 回归：render_panel() 输出/既有 A 测试（PANEL_A_*、ink、text golden）逐字节不变；旧 caption 断言仍过。PANEL_ITEMS 28 golden 不动。

### 4.3 golden / 数量
- **数量**：PANEL_LV_IDS==PANEL_A_IDS==tuple(range(1,23))+(27,28) 24；PANEL_LV_OMITTED_IDS==(23,24,25,26)；PANEL_C_IDS 20 项如上；PANEL_C_OMITTED_IDS==(5,10,11,12,13,14,19,22)；并集 == set(1..28)、交集空。断言 len(PANEL_LV_FIELD_RECTS)==24、len(PANEL_C_FIELD_RECTS)==20；禁止 28/28、20=28。
- **golden（测试独立抄一份，不从实现 dict 自证）**：
  - PANEL_LV_FIELD_RECTS==PANEL_A_FIELD_RECTS==独立的 PANEL_A_RECTS_GOLDEN；PANEL_LV_SELECTED_ID==5；LV 值文字 golden：除 A 的 31 条外，**删 AF.S（#16 无字），加 PEAK/OFF（#17）**；断言旧 "AF.S" 不在 LV 的 text 捕获，而 PEAK/OFF 在 #17 rect 内。
  - PANEL_C_FIELD_RECTS==独立的 PANEL_C_RECTS_GOLDEN（20 项）；PANEL_C_SELECTED_ID==23；C text golden 建议：{1:"Exposure Setting",2:"Program AE",4:"1:23'45\"",23:"P",6:"AUTO",7:"AUTO",8:"OFF",9:"HDR",9:"OFF",17:"PEAK",17:"OFF",15:"ON",24:"10",25:"10",20:"FHD",26:"30p",21:"SR",21:"ON",27:"05/05/2015  10:30 AM",3 badges "1","2",18 badge "1"}；断言 C 屏不出现 5/10–14/19/22 对应词（如 "100-3200","AF.S","JPEG","ISONR","NR","ISO","AA" 等，注意 "ISO" 不应在 C；"OFF" 只属 8/9/17、HDR 属 9）。
  - 值文字来源：以上都是 p.14 页图；#23 "P"/高亮、单位不做过度推断。
- **字体/适框**：继续用 _font(size)（Arial Bold），字号集 LV 同 A + PEAK 9；C {22,20,19,17,16,12,11,10,9}。对每个文本用 _text 捕获 bbox（同 m73 test 的捕获法）断言 bbox 落在所属 field rect 内；并使用 textlength 预算检查（fallback 时按 m70/m73 规则 pytest.skip，不静默 PASS）。C 新增字符串实测宽见 §3.3。
- **不越界**：所有 field rect 在 (10,4,470,304) 内且两两不相交（共享边界除外；C row3 col5 为空，不得画框）；外圈四 crop ink==0；getbbox() 在安全框内。C 的 216..266 空白带允许保持 BG（无 ink）。

### 4.4 像素 guard（m70/m73 同法；别用整格）
- 用 field rect **内缩 3px** 的 content box（exclude EDGE/TEXT border）计算 ink = #pixels max(R,G,B)>=60；**整格 guard 会被 EDGE=92 撑住而假 PASS，禁止**。
- LV：24 条 guard（同 A 的 24 id；#16/#17 新图形后实测再填 floor；其余可沿用 A 实测参考，floor 仍按 30–49% 实测取，不照抄未测值）。
- C：20 条 guard，对应 20 个 id，统一用 (x0+3,y0+3,x1-3,y1-3)：1:(17,9,307,27), 2:(17,33,307,53), 3:(335,9,367,53), 4:(375,9,466,53), 23:(13,67,95,109), 6:(106,67,188,109), 7:(199,67,281,109), 8:(292,67,374,109), 9:(385,67,467,109), 16:(13,119,95,161), 17:(106,119,188,161), 15:(199,119,281,161), 24:(292,119,374,161), 25:(385,119,467,161), 18:(13,171,95,213), 20:(106,171,188,213), 26:(199,171,281,213), 21:(292,171,374,213), 27:(13,269,374,301), 28:(385,269,467,301)。floor 全部实现后按实测 30–49% 填；首次先测后填，别写死估算。
- 非数字断言：**选中只此**：LV 是 #5（pixel (147,64)=TEXT (240,240,240) 与 (333,64)=EDGE (92,92,92)）；C 是 #23（如 (54,64)=TEXT vs 相邻 #6 顶边 (147,64)=EDGE；具体采样点以实现为准）；亮底填充验证 #23 底 (40,40,40)。
- 像素 floor 参考：A 的 m73 实测参考值（不是 LV/C 的）仅用于量级；LV/C 必须以新实现实测为准。新增测试捕获 _text 用 monkeypatch 同 m73；不要改原 A 测试的 golden。

## 5. 风险 / 未确定项

1. **读图分辨率**：p.14 面板截图约 300×180–300×200 px，放大后图标是剪影。已确认的差异：LV #16 人脸图标、#17 PEAK/OFF；C 的 20 字段集合、#23/#24/#25/#26/#20/#28 的可见值/图。**未确认**：LV 的 #8/#10/#13 等小图标是否与 A 逐图相同（本设计复用 A 近似）；#16 人脸/角括细节（只是近似）；C #23 高亮（仅凭首格边框偏亮 + 右下小勾推断）；C #24/#25 "10" 单位；C #18 只画 1 枚徽标（图上未见 2，合理推断为当前卡）；C #20 FHD 是否也隐含 #19（按覆层无 19 → 不画）。
2. **#28 A/LV**：A/LV 页图右端日期后看不出图标；C 图明确可见飞机。建议 A/LV 继续用 A 现占位箭头（inferred）并文案保留；若想更诚实可在 A/LV 的 #28 留空并在常量注 "unreadable, placeholder inferred"。
3. **选中项**：A 是 #5（值行）；LV 同为 #5（同图可见亮框）；C 是 #23（推断）。不要把 A 的 "首行" 错配到 #1/#2（A 的 #1/#2 无高亮）。
4. **不是 28/28**：A/LV 24/28、C 20/28；任何 caption/文档不得写成 28/28。三态并集 28（分模式），并非单屏完整。
5. **触发是宿主演示**：4WL/4WR 在真机/手册中不是切面板的键；manual 三种面板由拍摄模式/Live View 状态决定，主机无该状态。必须在 caption/help/报告标注「4WL/4WR 切变体为宿主演示，非真机行为」；与 m60 Playback 内 4WL/4WR 的宿主演示同级。不改固件/按键映射，不宣称真机键义。
6. **旧测试影响**：建议的 4WL/4WR 仅在 page=="panel" 生效 + 离开复位；现有 test_disp（status 上 4WL/4WR false）、Playback 4WL/4WR 测试、LIVE 行为保持不变。CAPTION_PANEL 不变；新增 caption 测试。若有人把 4WL/4WR 行为加到 status/select 会破现有测试，别做。
7. **字体 fallback**：同 m70/m73——无 Windows 字体时对应版式/ink 断言必须 skip，不静默 PASS；新增 text bbox 断言也如此。
8. **字体/坐标**：新字符串实测宽度都能放（§3.3），但实际渲染时仍要 textbbox 捕获验证；C 的 1:23'45" 转义/引号在 golden 中写清。
9. **预览/文档**：新增 docs/images 预览（panel_lv/panel_c 等）与 m54 刷新脚本、README/当前入口/docstring 的「A 模式仅一屏」说法需加更正/更新；历史报告不改只加更正块。这些是收尾成本。

## 6. 切分与工时（估计，未实测；现在 19:1x）

| 阶段 | 内容 | 估时 |
|---|---|---|
| S0（已完成） | 本设计（两屏表、坐标、切换、验收） | — |
| S1-LV 最小可用 | 加 PANEL_LV_* 常量 + render_panel_lv()（复制 A，改 #16/#17 图元/文字）+ caption_LV + 4WL/4WR 切换/复位 + info；旧 A 测试不动，跑聚焦测试 | **0.75–1.25h** |
| S1-C 最小可用 | 加 PANEL_C_* 常量 + render_panel_c()（20 字段坐标/图元，20 个 guard 框）+ caption_C + C 变体；跑聚焦 | **1–1.5h** |
| S2 验收 | LV/C text 捕获 golden/bbox、rect/外圈不越界、ink floor 实测填数、选中高亮像素、状态机/复位/边界测试；既有测试回归；fallback skip 验证 | **0.75–1h** |
| S3 收尾 | docstring、run_ui help/README/当前入口更正、预览重生成与目视、全量 check_all（若时间）、报告 | **0.5–0.75h** |

- 两屏总约 **2.5–3.75h**；**可断开切分**：先交 LV（最便宜、与 A 同坐标，低风险），C 作为独立 commit；若时间只够一屏，做 LV。若只做 C 不做 LV 不划算（C 改动大）。
- 现在约 19:1x；建议先 S1-LV+测试（≤1.25h）→ commit；再做 C。若必须在很短时间窗口，最低交付 = LV + 状态机测试 + caption；C 仅保留本设计报告。工作开始前先确认 lead 接受「4WL/4WR 宿主演示切换」；若要求不动 4WL/4WR 语义，可改 KEY91（改动量相同）。
- 不碰固件/镜像/基线/主门禁；纯宿主 realscreen + tests + docs。

## 7. 参考

- 手册：PDF p.14 / 印刷 p.12 三幅面板（A 上、Live View 中、C 下；txt 804–992 字段表；txt 797–798 "items vary"；示意图≠实机 txt 130–131）。覆层（TEMP 图 m74_LV_overlay / m74_C_overlay）是「编号归属」的唯一依据：LV 1–22,27,28；C 1,2,3,4,6,7,8,9,15,16,17,18,20,21,23–28。
- 现有实现：realscreen.py 的 PANEL_A_* (448–460)、render_panel (463–565)；RealStatusSource handle_key (1417–1449)；keylabels.REALSCREEN_KEY_ORDER (40)；m73 验收/ink 实测（_analysis/m73_control_panel_a.md:17–24）；tests/test_ui_realscreen.py 的 A 测试（353–477）为 LV/C 测试仿写模板。
- 本文未跑 pytest/check_all、未开窗口；未修改任何代码/测试/其它文件。TEMP 裁剪（m74_*.png）与 m74_crop*.py 只在 $env:TEMP，未入库、可弃。
