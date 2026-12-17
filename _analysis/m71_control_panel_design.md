# m71：Control Panel A 模式（A mode）手册真版式设计（v20 A7 候选，只读）

- 时点：Get-Date 2026-12-18 04:34:50 +08:00 起；本文件写于约 04:50（本机时钟）；HEAD ab262ec。仅写本文件，未改 tracked 文件，未跑 tests。
- 依据：_analysis/refs/pages/p14.png（PDF p.14 / **印刷 p.12**）；临时高倍裁剪 m71_A / m71_Aov / m71_Atop / m71_Abot（TEMP，见 §8）；_analysis/m47_routea_manual_next.md §3.4/§3.3；k3ii/ui/realscreen.py 的 render_panel(446–473)、PANEL_ITEMS(210–221)、CAPTION_PANEL(60–63)；tests/test_ui_realscreen.py(115–138, 327–349)；m70_evidence_seeds.md。
- 性质：**纸面设计 + TEMP 临时原型**，坐标是设计值，不是已实现实测；文中的「原型 ink」仅作 guard 起步参考，最终 floor 必须以实现后实测为准。

## 0. 结论

**只做 A 模式一屏（p.14 左上相机图标 mode），24/28 个字段（1–22,27,28；23–26 属 C 模式，A 画面没有）；5 列×3 行 + 顶部 header + 宽选中值行 + 底行。** 色板/字体/圆角沿用 Status；**唯一高亮 = #5 值行（ISO AUTO Setting 100-3200）**。估 **1.5–2.5h**（最小可交 1–1.5h）；**07:30 前值得做，但必须 scope-lock**（不做 Live View / C 模式、不改状态机/按键、不重开逆向）。

## 1. 方案范围（硬边界）

- 做：只替换 render_panel() 的屏内容为 p.14 的 **A 模式**面板；函数名/签名/480×320/RGB/纯 PIL 不变；DISP 三态（status→panel→select→status）与 page="panel" 不变；CAPTION_PANEL、SOURCES 双标保留。
- 不做：**When shooting with Live View** 面板（p.14 中图，字段同编号但图标不同，如 PEAK/ON）与 **C mode** 面板（p.14 下图：23 Exposure Setting / 24 Recording Sound Level / 25 Playback Sound Volume / 26 Framerate，覆盖若干 A 项）。不新增按键、不改 handle_key / InputBridge / PANEL_ITEMS 名单。
- 屏内**不加** 1–28 数字标注、Control Panel (host) 标题、1-28=... 脚注（旧索引格才有）；屏内不印字段名（同 Status，只画值/图元；字段↔坐标映射在本报告/常量）。外侧 caption、info.source、example_values 仍是诚实边界。
- **24 个在屏字段**依据：p.14 A 模式编号覆层是 1–22 + 27 + 28，**没有 23–26**；28 项全表是跨模式并集。文案/验收必须写「A 模式 24 字段（23–26 属 C 模式）」，不得谎称 28/28 在屏。

## 2. 手册 A 模式画面读图（值 / 图标 / 来源）

编号覆层（m71_Aov）：顶两行 [1 宽][3][4] / [2 宽][3][4]；次行 [5 宽跨3列][6][7]；**5 列×3 行** [8..12]/[13..17]/[18..22]；底行 [27 宽][28]；无 23–26。字段原文用 PANEL_ITEMS[i-1]（txt 805–992）。

| # | 字段原文 | 值/文字（p.14 图） | 图标方案 | 来源 |
|---|---|---|---|---|
| 1 | Function name | ISO AUTO Setting (19px) | — | 页图可读 |
| 2 | Setting | Adjustment Range (19px) | — | 页图可读 |
| 3 | Card slot number | 徽标 1 / 2 | 方框徽标；第一行有 ▶ 三角 | 页图可读，三角语义未知 |
| 4 | Number of recordable still pictures/Movie recordable time | 12345 ×2 行 | 16px 右对齐 | 页图可读 |
| 5 | ISO AUTO Setting | 100-3200；小字 ISO / AUTO | **选中高亮**（TEXT 2px 边+亮底）；右端 ∨ | 页图可读（高亮行） |
| 6 | Highlight Correction | AUTO | 菱形小图标 | 值可读，图标近似 |
| 7 | Shadow Correction | AUTO | 圆拱/山形 | 值可读，图标近似 |
| 8 | Digital Filter | OFF | 同心圆 | 值可读，图标近似 |
| 9 | HDR Capture | HDR / OFF 两行 | — | 页图可读 |
| 10 | Pixel Shift Resolution | OFF | 3×3 点阵 | 值可读，图标近似 |
| 11 | High-ISO NR | ISONR / AUTO 两行 | — | 页图（OCR 级） |
| 12 | Slow Shutter Speed NR | NR / AUTO 两行 | 小钟圆 | 值可读，图标近似 |
| 13 | Distortion Correction | OFF | 3×3 点阵 | 值可读，图标近似 |
| 14 | Peripheral Illumination Correction | OFF | 小方框 | 值可读，图标近似 |
| 15 | AF Assist Light | ON | 四芒星 | 值可读，图标近似 |
| 16 | AF Mode/Contrast AF | AF.S | — | 页图可读 |
| 17 | Focusing area (AF point)/Focus Peaking | 无文字 | 黑底圆角框 + 中央白方点 | 图在，无值 |
| 18 | Memory Card Options | 无文字 | ▶ 箭头 + [1]/[2] 两徽标 | 图在，无值 |
| 19 | File Format | JPEG | — | 页图可读 |
| 20 | JPEG Recorded Pixels and Quality Level/Movie Recorded Pixels | L + 3 星（竖排） | 大 L + 3 颗星 | 页图可读；星=质量推断 |
| 21 | Shake Reduction/Movie SR | SR + ON | 手形用 SR 文字近似 | 值可读，手形近似 |
| 22 | AA Filter Simulator | OFF | 斜线阴影方框 | 值可读，图标近似 |
| 27 | Current date and time | 05/05/2015  10:30 AM (20px) | — | 页图可读 |
| 28 | Destination | **A 图右端看不出** | **建议**借 C 模式图的右向箭头 → 占位，标 inferred | **推断/借用，不是 A 图实证** |
| — | 23–26 | — | **A 模式不画**（C 模式） | p.14 覆层无 23–26 |

**选中高亮**：A 图里带亮框的是「ISO AUTO Setting / 100-3200」这一**值行** = **#5**（#1/#2 只是文本行、无框）。实现注释请写「#5 值行选中」，不要写「首行」。PANEL_A_SELECTED_ID = 5；#5 = TEXT 2px 边 + 底 (40,40,40)，其它 23 格 = EDGE 1px + PANEL 底。

## 3. 480×320 坐标级版式

### 3.1 全局 / 风格（与 Status 一致）

- W,H=480,320；BG=(15,15,15)、PANEL=(26,26,26)、EDGE=(92,92,92)、TEXT=(240,240,240)、DIM=(170,170,170)；选中底 (40,40,40)（不引入新色/ORANGE）。
- 用现有 _font(size)（Arial Bold）、_text、_box；普通格 radius=4、1px EDGE；#5 radius=4、2px TEXT。无外部素材。
- 距屏边 10；**内容安全框 (10,4,470,304)**；底 16px 留空（不放 host 注，caption 在窗口外，同 Status）。外圈 (0..9 / 471..479 / 0..3 / 305..319) 必须全 BG。
- 列 x0 = 10,103,196,289,382（列宽 88，gap 5，末列到 470）；行 y0 = 110,162,214（高 48，gap 4）。header (10,4,470,60)；值行 y 64..106（高 42）；底行 y 266..304（高 38）。

### 3.2 ASCII 版图

    10                    103        196        289        382          470
4   ┌──────────────────────────────────────────────────────────────────────┐
    │ 1 ISO AUTO Setting        [▶][1] 12345                               │ 60
    │ 2 Adjustment Range            [2] 12345                               │
64  ├──────────────────────────────────────────────────────────────────────┤
    │ #5 选中 (10..284) ISO/AUTO [100-3200] ∨ │ 6 ◇AUTO │ 7 ⌒AUTO          │ 106
110 ├──────────┬──────────┬──────────┬──────────┬──────────┤
    │8 OFF     │9 HDR OFF │10 OFF    │11 ISONR  │12 NR AUTO│
162 ├──────────┼──────────┼──────────┼──────────┼──────────┤ 158
    │13 OFF    │14 OFF    │15 ON     │16 AF.S   │17 [■]    │ 210
214 ├──────────┼──────────┼──────────┼──────────┼──────────┤
    │18 →[1]/[2]│19 JPEG   │20 L ★★★  │21 SR ON  │22 OFF    │ 262
266 ├──────────────────────────────────┴──────────┼──────────┤
    │ 27 05/05/2015  10:30 AM                              │ 28 →      │ 304
    └──────────────────────────────────────────────────────────────────────┘

### 3.3 字段 rect 总表（x0,y0,x1,y1；含端点像素）

| # | 简称 | RECT | 内部文字（字号） | 图元 |
|---|---|---|---|---|
| 1 | Function name | (14,6,310,30) | ISO AUTO Setting 19 @(16,8) la | — |
| 2 | Setting | (14,30,310,56) | Adjustment Range 19 @(16,31) la | — |
| 3 | Card slot number | (332,6,370,56) | 徽标 1 (346,8,368,28)、2 (346,32,368,52) 11px mm | ▶ 三角 (332,16)-(344,26) 仅首行 |
| 4 | Number of recordable… | (372,6,469,56) | 12345 16px ra @(466,8)/(466,32) | — |
| 5 | ISO AUTO Setting（选中） | **(10,64,284,106)** | ISO/AUTO 7px @(18,68)/(18,80)；100-3200 27px lm @(60,85) | 2px TEXT 边+底 (40,40,40)；∨ 线 (264,82)-(270,90)-(276,82) |
| 6 | Highlight Correction | (289,64,377,106) | AUTO 11 @(331,80) | 菱形 (304,74)-(316,85)-(304,96)-(292,85) |
| 7 | Shadow Correction | (382,64,470,106) | AUTO 11 @(423,80) | 圆拱弧+底线 (391..415,74..104) |
| 8 | Digital Filter | (10,110,98,158) | OFF 12 @(41,127) | 同心圆 (16,124)-(34,142) |
| 9 | HDR Capture | (103,110,191,158) | HDR 9 ma @(147,117)；OFF 12 ma @(147,130) | — |
| 10 | Pixel Shift Resolution | (196,110,284,158) | OFF 12 @(228,127) | 3×3 方块 (203..218,124..139) |
| 11 | High-ISO NR | (289,110,377,158) | ISONR 9 ma @(333,118)；AUTO 9 ma @(333,131) | — |
| 12 | Slow Shutter Speed NR | (382,110,470,158) | NR 9 @(412,117)；AUTO 9 @(412,131) | 钟圆 (391,123)-(409,141)+指针 |
| 13 | Distortion Correction | (10,162,98,210) | OFF 12 @(41,179) | 3×3 点阵 (17..31,178..192) |
| 14 | Peripheral Illumination Correction | (103,162,191,210) | OFF 12 @(133,179) | 方框 (110,178)-(128,196)+内框 DIM |
| 15 | AF Assist Light | (196,162,284,210) | ON 12 @(239,179) | 四芒星 (215,184) r=8 |
| 16 | AF Mode/Contrast AF | (289,162,377,210) | AF.S 17 @(302,180) la | — |
| 17 | Focusing area (AF point)/Focus Peaking | (382,162,470,210) | — | **修正** 黑底圆角框 (394,173)-(446,199)，fill=(8,8,8)，中央白方点 (416,182)-(426,192) |
| 18 | Memory Card Options | (10,214,98,262) | — | 箭头 (15..32,231..240)；徽标 1 (35,219)-(55,238)、2 (35,240)-(55,259) 10px |
| 19 | File Format | (103,214,191,262) | JPEG 17 @(112,224) la | — |
| 20 | JPEG Recorded Pixels and Quality Level/Movie Recorded Pixels | (196,214,284,262) | L 26 @(205,219)；★×3 竖排 | _sparkle @(236,224/235/246) r=6 |
| 21 | Shake Reduction/Movie SR | (289,214,377,262) | SR 13 @(300,231)；ON 9 @(325,234) | 手形用 SR 文字近似 |
| 22 | AA Filter Simulator | (382,214,470,262) | OFF 12 @(420,229) | 方框 (391,225)-(414,248)+4 斜线 DIM |
| 27 | Current date and time | (10,266,377,304) | 05/05/2015  10:30 AM 20 @(16,275) la | — |
| 28 | Destination | (382,266,470,304) | — | **推断占位**：右向箭头 线 (414,285)-(447,285)+头 (447,285)/(438,280)/(438,290)，借 C 图；A 图不可辨 |

- 高亮验证：仅 #5 用 TEXT width=2；其它 EDGE=1。原型实测 getpixel((147,64))==(240,240,240)（#5 顶边）、(333,64)==(92,92,92)（#6 顶边）。
- 可选：header 的 1–4 可整体当一绘制块；只需 FIELD RECT 表一致。

### 3.4 常量骨架（可粘贴）

    PANEL_A_IDS = tuple(range(1,23)) + (27,28)      # 24
    PANEL_A_OMITTED_IDS = (23,24,25,26)              # C mode only
    PANEL_A_SELECTED_ID = 5
    PANEL_A_FIELD_RECTS = {1:(14,6,310,30), 2:(14,30,310,56), 3:(332,6,370,56),
      4:(372,6,469,56), 5:(10,64,284,106), 6:(289,64,377,106), 7:(382,64,470,106),
      8:(10,110,98,158), 9:(103,110,191,158), 10:(196,110,284,158),
      11:(289,110,377,158), 12:(382,110,470,158), 13:(10,162,98,210),
      14:(103,162,191,210), 15:(196,162,284,210), 16:(289,162,377,210),
      17:(382,162,470,210), 18:(10,214,98,262), 19:(103,214,191,262),
      20:(196,214,284,262), 21:(289,214,377,262), 22:(382,214,470,262),
      27:(10,266,377,304), 28:(382,266,470,304)}
    PANEL_A_INK_GUARDS = {i: (x0+3,y0+3,x1-3,y1-3) for i,(x0,y0,x1,y1) in PANEL_A_FIELD_RECTS.items()}

## 4. 新版 render 验收判据

### 4.1 数量 / golden / 词条原文

1. PANEL_ITEMS 不动（28 项原文，现有 golden 保持绿）；render 用 PANEL_ITEMS[i-1] 取字段名，不复制第二份。
2. len(PANEL_A_IDS)==24；== tuple(range(1,23))+(27,28)；与 PANEL_A_OMITTED_IDS (23,24,25,26) 并集 =1..28、交集空。不得宣称 28 项在屏。
3. 屏幕值 golden（p.14 A 图）：5=100-3200；6/7=AUTO；8=OFF；9=HDR OFF；10=OFF；11=ISONR AUTO；12=NR AUTO；13=OFF；14=OFF；15=ON；16=AF.S；19=JPEG；20=L+★×3；21=SR ON；22=OFF；27=05/05/2015  10:30 AM；1=ISO AUTO Setting；2=Adjustment Range；4=12345；3=1/2；17/18=仅图元；28=带 inferred 标记的占位。PANEL_A_SELECTED_ID==5。
4. PANEL_A_FIELD_RECTS 与 §3.3 全等（golden 单独抄一份测试，防「改实现顺手改 golden」）。画面不得出现 23–26 的标签或非面板词（Drive Mode 等）。
5. 确定性：render_panel() 两次 tobytes 相同；size (480,320) RGB；return empty 不可。

### 4.2 不越界

- 24 rect 全 0<=x0<x1<=480, 0<=y0<y1<=320 且在各 (10,4,470,304) 内；两两面积交 0（可共边）；#5/#6 gap 5。
- 外圈全 BG（max(R,G,B)<60）：crop((0,0,10,320))、((471,0,480,320))、((0,0,480,4))、((0,305,480,320)) 均 0 ink。原型实测上/左/右(471+)/下(305+) = 0。
- im.getbbox() 须在 (10,4,470,304) 内；不得有旧 "Control Panel (host)" 标题/编号注/数字标签的文本或像素区。

### 4.3 像素 guard（m70 同法）

- **必须用内缩内容框**（field rect 内缩 3px）作 guard；**不可用整格 rect**：EDGE=92>=60，整格 guard 在文字全删时仍被边框撑住（假 PASS；原型 #8 整格 313 vs 内缩 175；#5 2289 vs 1355）。
- PANEL_A_INK_GUARDS 24 条一一对应 24 个 id；ink 口径同 m70（max>=60 的像素数）。**实现后先测实际 ink，再按 30–49% 填 floor**；禁止留 0/过松假 guard。TEMP 原型内缩 ink 量级（**未入库，#16/#17 放错格不可用**）：1 1167、2 1259、3 197、4 558、5 1355、6 192、7 190、8 175、9 192、10 180、11 242、12 233、13 180、14 211、15 178、18 238、19 285、20 279、21 165、22 270、27 1435、28 106 → 24 项逐项 guard 可行，16/17 实现后重测。
- 必需非数字断言：选中高亮只此 #5（顶边取样 (147,64)=TEXT 而 (333,64)=EDGE）或等价「#5 亮 #6 暗」；24/24 ink guard；26 项 STATUS_INK_GUARDS 等既有测试不受影响。

### 4.4 字体 / 文字适合框

- 继续 _font(size)，不新增字体；字号集 {27,20,19,17,16,13,12,11,10,9,8,7} 如上表。
- 用 ImageDraw.textlength(text,font=_font(size)) 与分配 rect 宽比较（<=宽-4）；实测样例 19px ISO AUTO Setting 163<296；27px 100-3200 114<200；20px 日期 200<356；16px 12345 45<93；17px AF.S 38<70。textbbox 也须落在分配 rect 内。
- 字体 fallback（Pillow 默认位图）不得静默 PASS：照 m70 用 pytest.skip("无 Windows 字体（fallback）；A 模式版式未验证")。
- 现有 test_wrap_label… 可保留：wrap_label 保留（旧测试仍引用），新版 render 不调用它。

### 4.5 caption / docstring / tests 同步（硬要求）

- 新 CAPTION_PANEL 必须含「印刷 p.12」「PDF p.14」「控制面板」「宿主绘制」「手册」「非固件像素」；删掉「非手册版面」「字段索引格」，改「A 模式版式近似复刻」：
  「背屏：K-3 II 控制面板（A 模式）· 按官方手册 印刷 p.12（PDF p.14）A 模式画面近似复刻（宿主绘制 · 数值为手册示例 · 非固件像素）」
- **必改旧测试** tests/test_ui_realscreen.py:137-138：现断言 CAPTION_PANEL 含「字段」「非手册版面」→ 改成断言「A 模式」「近似复刻」；保留双标页/宿主绘制/非固件像素。
- **必改**：realscreen.py docstring 第 6、22 行与 render_panel docstring（「字段索引格/非手册版面」）；实现时 grep docs 里「4×7/字段索引格」（入口 12-18:38、收口 v20.0:75 至少加更正块，不改历史 m47/m48）。
- SOURCES["panel"] 不变：manual 印刷 p.12 (PDF p.14)；example_values True 不变。可选加 info["panel_mode"]="A"、info["fields_drawn"]=24（若加则测试断言；不得写 28）。
- 重建 docs/images/k3ii-realscreen-panel.png 与 -four.png（m54 脚本）。其他 tests：test_disp_cycles…、STATUS/Playback 守卫不动；import 白名单不变。

## 5. 风险 / 未确定项（别把推断当实测）

1. 扫描只有约 300×180px：8× 后小图标仍 3–5px 级；8/10/13/14/15/21/22/7 的图标只能「剪影近似」，不得称语义/像素级复刻；页图文字边缘模糊。
2. 值归属：ISONR/HDR/L 的写法；#20 的 3 星=质量是推断；#17 只是靶点；#21 手形→SR 文字；**#28 A 图不可辨**，借 C 图箭头为占位（或留空并记「未见值」，不可谎称从 A 图读到）；#3 ▶ 三角语义未知；#12345 两行=卡1/卡2，不是两字段。
3. 坐标是本报告为 480×320 重新排的（按 5 列×3 行结构），不是从 30–40px 扫描的像素比例直译；边界按比例近似。
4. 选中高亮：m47 的「首行」措辞有歧义；图上是 **#5 值行**亮框（#1/#2 无框）。测试锁 PANEL_A_SELECTED_ID=5。
5. 范围偷换：A 屏 24/28（23–26 属 C 模式）；若要求 28 项在屏 = 做 3 套屏，超 A7，不做。
6. 字体差异、fallback skip 的诚实；旧 wrap_label 测试与新式无关但保留。
7. 改动面：改 caption 会连改 1+ 旧测试 + docs 说法；估 0.25–0.5h，务必计入。
8. 回归低但非零：render_panel 被 docs 预览/m54/selfcheck 引用，输出 sha 会变（无 panel 像素 golden，故不红）；新 guard 需实现后实测。

## 6. 实现切分 / 工时 / 07:30 前做不做

| 级 | 内容 | 估时 |
|---|---|---|
| S0（已做） | 本报告：坐标、值 golden、guard 框、风险 | — |
| S1 最小可用 | 改 render_panel 画 24 字段；常量 FIELD_RECTS；改 CAPTION_PANEL + 1 条旧 caption test；跑 tests/test_ui_realscreen.py | **1–1.5h** |
| S2 验收 | 24 条 PANEL_A_INK_GUARDS（实测后填 floor）、高亮点、rect/边距/字宽测试、golden；selfcheck+相关 pytest | **0.5–0.75h** |
| S3 收尾 | docstring/docs 4×7 更正、重生成预览、全量（如时间）、报告 | **0.5–0.75h** |

- **总 1.5–2.5h**。现在 04:50 → 07:30 还有约 2h40m；**值得做**：这是 v18 R4/v19-20 最大可选打磨、纯宿主 canvas、不碰固件/基线/主门禁。但限时：**05:15 前未开改 → 不做；06:40 前 S1+S2 未完成 → 停扩，按 S1 现状提交或回滚**（旧 4×7 索引格是诚实且绿的，不丢脸）。
- 最小止损：若只 1h，做 S1（改 render+caption+1 test）即可交；S2 超时可回滚 S2 不留假 guard。必须写清 A 24/28。

## 7. 参考行号

- 28 项全表 txt 805–992：#1 805–806, #2 809–810, #3 815, #4 817–819, #5 826–827, #6 828–830, #7 836–838, #8 843–844, #9 845–846, #10 847–849, #11 807–808, #12 811–813, #13 820–822, #14 823–825, #15 831–832, #16 833–835, #17 839–842, #18 850–852, #19 968–969, #20 972–976, #21 984–986, #22 991–992, #23 970–971, #24 977–979, #25 980–981, #26 982–983, #27 987–988, #28 989–990。
- 手册声明示意图≠实机 txt 130–131；三套面板/items vary txt 795–804、797–798、966；页序 PDF p.14 = 印刷 p.12。
- 本文未跑 pytest/check_all、未开窗口；「原型 ink」来自 TEMP 的 m71_proto.py，仅参考。

## 8. 未入库临时产物（可忽略）

- $env:TEMP\dsh-xdaFuS\m71_A.png / m71_Aov.png / m71_Atop.png / m71_Abot.png（p.14 A 模式 8–12× 裁剪）、m71_proto.png / m71_proto.py（初版原型；#17 放错格，**§3.3 已修正到 col5，勿当实现**）。
- 未新建 _analysis 图片/脚本；唯一写入 = 本 md。
