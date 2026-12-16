# m47 路线 A 资料设计：下一屏 / 现有 Status·Control Panel 审计（只读调查，2026-12-16）

> 任务：task-2（负责人 routea）。只读调查 + 本报告；**未改任何源码/测试/文档**，**未跑 pytest/check_all**（全量测试正在跑）。
> 手册依据：_analysis/refs/k-3-2.txt（txt 行号）、_analysis/refs/k-3-2.pdf、_analysis/refs/pages/p10..p21.png；页图/裁剪为本次现做，见 §5。
> 本文所有「手册画面/示例值」均为**手册示意图**，不是实机像素或机内状态。手册自己声明「illustrations and the display screen of the monitor in this manual are different from the actual ones.」（txt 130–131，PDF p.5）。

## 0. 结论摘要（先看这里）

1. **立即要修（P0，打磨）**：PANEL_ITEMS 与手册 p.14 的 28 项名单严重不符——漏 6 项（High-ISO NR / Slow Shutter Speed NR / Distortion Correction / Peripheral Illumination Correction / AF Assist Light / AA Filter Simulator）、混入 5 项非面板项（Drive Mode / Flash Mode / White Balance / Custom Image / Focus Method）、#9/#10 顺序对调、#20 拆成两项、多处截短。STATUS_ITEMS 26 项数量对，但 #3、#26 被截短。详见 §3。
2. **推荐下一屏（性价比最高）**：**Shooting Info Display selection screen**（取景器模式 4 选项版，PDF p.15 = 印刷 p.13；缩略图在 PDF p.12 = 印刷 p.10）。它是手册 G（INFO）流程里 Status → Control Panel → **选择屏** 的第三步，**只用现有 KEY8F（DISP）就能闭环**，不需要新按键/固件，估计改动 0.5–1.5 h（未实测）。详见 §4。
3. **下一块大屏（随后）**：Live View（PDF p.13 = 印刷 p.11，26 字段）。价值最高，但入口是 K（Live View/REC，**不在现有 6 键** KEY_ORDER 里），且画面主体需要一个「Live 画面占位」并明确标注示意；估计 2–4 h+。Playback（50 字段 + 14 字段 + 5 种模式，还需「已拍图像」）、菜单（需四向+OK 导航）不推荐现在做。
4. **口径坑**：代码/caption 里的「手册 p.12 / p.14」都是 **PDF 页序**；手册自己的页码是印刷页，**PDF = 印刷 + 2**（PDF p.12 = 印刷 p.10，PDF p.14 = 印刷 p.12）。面向读者的 caption 建议双标：「印刷 p.10（PDF p.12）」。

## 1. 页码口径与证据来源

- txt 的 ===== PAGE N ===== 即 **PDF 页序**（也就是 _analysis/refs/pages/pN.png 的 N）。紧跟页边界后的角标数字（如 PDF p.12 的 10，txt 500）是**印刷页码**。
- 已核映射（PDF → 印刷）：p.12→10（Monitor Display / Status Screen）；p.13→11（Live View）；p.14→12（Control Panel）；p.15→13（Shooting Info Display 选择屏 + 竖持说明）；p.16→14（Playback Mode / Detailed）；p.17→15（Detailed 续 + Histogram）；p.18→16（Viewfinder）；p.19→17（LCD Panel / Electronic Level）；p.20→18（How to Change / Direct keys / Control Panel）；p.21→19（Using the Menus）；p.22→20…p.28→26（Menu List）；p.37→35（Shooting with Live View）；p.38→36（Reviewing Images）；p.68→66（Playback Mode Palette）。
- 代码/旧报告一律用 PDF 页序（realscreen.py:5-7, 32, 35, 185；m45_realscreen_and_clicks.md:8, 58, 67-68）。不是错数据，但**和手册正文互引的 p. 数不一致**（手册 p.13 是选择屏，PDF p.13 是 Live View；手册 p.12 是 Control Panel，PDF p.12 是 Status Screen）。本报告一律写「PDF p.N / 印刷 p.M」。

---

## 2. 候选屏清单与逐屏资料

| # | 候选 | PDF 页 / 印刷页 | txt 行 | 形态 | 字段量 | 手册进入方式 | 现有 6 键能否进 |
|---|---|---|---|---|---|---|---|
| A | **Shooting Info Display selection screen** | PDF p.15 / 印刷 13（表）；缩略图 PDF p.12 / 印刷 10 | 999–1045；缩略图 556–563 | 居中浮层，标题 + 图标行 | 取景器 4 选项 / Live View 2 选项 | 控制面板显示时按 G（INFO）；C/D 选、E 确认 | ✅ KEY8F（但 G↔DISP 未实机证实） |
| B | **Live View**（Standard Information Display） | PDF p.13 / 印刷 11 | 687–750（字段）、751–788（示意值）；入口 3193–3201；退出 3231–3232 | 全屏画面上叠 26 个编号字段 | 26 | 按 K（Live View/REC 按钮，p.35）显示 Live View；再按 K 退出 | ❌ K 不在 KEY_ORDER（app.py:25） |
| C | **Playback**：Playback Info Display selection + Standard / Detailed / Histogram / RGB Histogram / No Info | PDF p.16–17 / 印刷 14–15 | 1088–1123（模式）、1152–1456（Detailed 50 项）、1457–1486（Histogram 14 项）；入口 3270–3274 | 全屏图像 + 信息；选择屏为居中浮层 5 图标 | Standard 无编号表；Detailed 50；Histogram 14 | 按 3（Playback 按钮）进回放；G 打开 Playback Info Display 选择屏，C/D 选、E 确认 | ❌ 3 不在 KEY_ORDER；也没有已拍图 |
| D | **Menu / Using the Menus**（A1–A4、B1–B2、C1、D1–D4、E1–E4 标签） | PDF p.21 / 印刷 19；Menu List PDF p.22–28 / 印刷 20–26 | 1791–1886；菜单表 1893–2615 | 全屏列表 + 顶部类别/页签 + 底部 Exit/Cancel/OK | 多层菜单，规模大（不逐项录） | 按 F（MENU）打开/退出；Q/R 换类别/页签，A/B 选，E 确认，D 弹子菜单 | ⚠ 入口 KEY90=MENU 在，但四向/OK 不在 |
| E | 其它：Electronic Level / Electronic Compass / Display Off（选择屏选项）；竖直状态屏/面板；Viewfinder；LCD Panel；Playback Mode Palette | PDF p.15 / 印刷 13；p.18 / 印刷 16；p.19 / 印刷 17；p.68 / 印刷 66 | 1011–1023、1029–1035、1047–1068；1555–1620；1640–1713；5713–5812 | 见 §2.5 | 见 §2.5 | 多数从选择屏选项或旋转机身触发；Viewfinder/LCD 不是背屏 | — |

### 2.1 A：Shooting Info Display selection screen（推荐）

**页码纠正**：任务示例里写「Shooting Info Display selection screen p.12」——完整说明表在 **PDF p.15（印刷 13，txt 999–1045）**；p.12（印刷 10）只是底部一张缩略图（txt 556–563 的「Shooting Info Display selection screen」标注）。不要把说明页写成 p.12。

- 进入（手册原文，txt 999–1001）："You can change the type of information displayed in standby mode by pressing G while the control panel is displayed. Use CD to select the type and press E."；另见 txt 510–513："Press G in standby mode to display the “control panel” ... You can change the type of information displayed in standby mode by pressing G while the control panel is displayed. (p.13)"。
- 字段原文（就是选项标签，英文；两套，txt 1002–1045）：
  - **When shooting with the viewfinder**（4 项）：**Status Screen**（Displays the settings for shooting with the viewfinder. (p.10)）；**Electronic Level**（Displays the camera angle. A bar scale indicating the horizontal camera angle appears at the bottom of the screen, and a bar scale indicating the vertical camera angle appears on the right side. When the angle exceeds the range that can be displayed in the scale, the indicators on the scale are displayed in red.）；**Display Off**（Nothing is displayed on the monitor.）；**Electronic Compass**（Turns on the GPS function and displays the current latitude, longitude, altitude, lens direction, and Coordinated Universal Time (UTC).）
  - **When shooting with Live View**（2 项）：**Standard Information Display**（The Live View image and the settings for shooting with Live View are displayed. (p.11)）；**No Information Display**（Certain icons, such as those for the exposure mode and drive mode, are not displayed.）
  - 说明：p.15 的表把 6 个选项按「取景器 / Live View」两种拍摄状态分栏，**不是同一屏 6 项**（txt 1002、1003 是分节标题）。
- 示例值：无数值。p.12 缩略图标题为 "Status Screen"（即示例选中第一项 Status Screen），下方 **4 个图标**（取景器模式）。
- 版面分区（据 PDF p.12 缩略图，印刷 10；裁剪 m47_routea_p12_standby_trio.png）：屏幕主体仍是状态屏（P、1/250、F5.6、ISO 1600 等仍在背后可见）；**居中偏下的深色圆角浮层**：顶部一行居中标题（示例 Status Screen），其下一行 4 个图标横排；第 1 个是网格/列表图标，之后依次为带横线的圆（水平仪）、斜杠方框（Display Off）、罗盘圆（指南针）。
- 注意：手册**没有给出 Live View 状态下 2 选项选择屏的截图**，只有文字表；若实现 Live View 版，图标/排布属推断，须标注。

### 2.2 B：Live View（PDF p.13 / 印刷 11）

**进入/退出**：PDF p.37（印刷 35，txt 3193–3201）"1 Press K in Step 6 on “Shooting with the Viewfinder” (p.34). The Live View image is displayed on the monitor."；p.10 按键表（txt 404–406）"d Live View/REC button (K/a) — Displays the Live View image. (p.35) ... Starts/stops recording a movie in C mode. (p.40)"；txt 3231–3232 "K Exits shooting with Live View."。另 txt 684–686："In [Live View] of the A3 menu, you can change the settings of the items displayed on the monitor during Live View. (p.21)"。

**字段原文（26 项，英文；txt 688–750）**：

| # | 字段 | # | 字段 |
|---|---|---|---|
| 1 | Exposure Mode | 14 | Electronic Level (vertical tilt) |
| 2 | Flash Mode | 15 | Histogram |
| 3 | Drive Mode | 16 | EV Compensation |
| 4 | White Balance | 17 | EV bar scale |
| 5 | Custom Image | 18 | Operation guide |
| 6 | Digital Filter/HDR Capture/Pixel Shift Resolution | 19 | AE Lock |
| 7 | Wireless LAN status | 20 | Shutter speed |
| 8 | GPS positioning status | 21 | Aperture value |
| 9 | AE Metering | 22 | Sensitivity |
| 10 | Shake Reduction/Horizon Correction/Movie SR | 23 | File Format |
| 11 | Battery level | 24 | Card slot number in use |
| 12 | Temperature warning | 25 | Image storage capacity |
| 13 | Electronic Level (horizontal tilt) | 26 | Face detection frame (when [Contrast AF] is set to [Face Detection]) |

- 示例值（p.13 图；txt 751–788；裁剪 m47_routea_p13_liveview_full_hi.png）：P、AWB、HDR AUTO、1/2000、F2.8、1600（ISO AUTO）、99999、+1.7EV、±0EV、RAW 等；右图另示 Face Detection 方框（26）。两幅截图为同一组示例值（左图带编号标注，右图示范人脸框）。
- 版面分区（据 PDF p.13 截图 + 编号引线；裁剪见 §5）：**顶栏一行 1–11**（从左到右：曝光模式、闪光、驱动、白平衡、自定义影像、数码滤光/HDR/像素偏移、无线 LAN、GPS、测光、SR、电池）；**左缘 12**（温度警告，温度计形）；**右侧/右缘** 13（水平电子水平仪，顶栏下横条）、14（垂直水平仪，右侧竖条）、15（左下角小直方图）、16（EV 补偿 +1.7EV）、17（EV 条标尺）、18（操作引导 ±0EV）；**底部一行 19–25**（AE Lock、快门 1/2000、光圈 F2.8、ISO 1600、RAW、卡槽 1、99999）；**画面中部 26** 人脸检测框。
- 备注：15 Histogram 位置据 p.13 画面（左下角小直方图）；编号引线 15 位于贴近左缘处，页图小，若实现前建议再用原 PDF 放大确认。

### 2.3 C：Playback（PDF p.16–17 / 印刷 14–15）

**进入**：PDF p.38（印刷 36，txt 3270–3274）"Press 3. The camera enters playback mode and the most recently captured image is displayed (single image display)."；txt 1088–1091 "Press G to change the type of information displayed in single image display. Use CD to select the type and press E."；备忘 txt 1092–1098：选择结果关机再开会保留；若 A4 的 [Memory]→[Playback Info Display] 设为 S(Off)，开机总是先显示 Standard Information Display。

**5 种模式原文（txt 1099–1123）**：
- **Standard Information Display**：Captured image, file format, exposure parameters, and operation guide indicators are displayed.（无数值编号字段表）
- **Detailed Information Display**：Detailed information on how and when the image was taken is displayed. (p.14)（50 字段，见下）
- **Histogram Display**：Captured image and brightness histogram are displayed. (p.15) / Not available during movie playback.
- **RGB Histogram Display**：Captured image and RGB histogram are displayed. (p.15) / Not available during movie playback.
- **No Information Display**：Only the captured image is displayed.

**Playback Info Display selection screen（PDF p.16 图，裁剪 m47_routea_p16_playback_select_hi.png）**：居中浮层（覆盖在标准回放画面上，背景仍有图像和 100-0001、1/2000 F2.8 ISO 200 +0.3 等）；标题一行（示例 Standard Information Display）+ 下方 **5 个图标**横排；手册说明用 C/D 选、E 确认。不是 6 个图标。

**Detailed Information Display 字段原文（1–50，英文；txt 1152–1456）**：

| # | 字段 | # | 字段 |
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

（#23 的手册行文为 HDR Capture (p.59)/Pixel Shift Resolution (p.60)/AA Filter Simulator (p.61)；#26 为 JPEG Recorded Pixels (p.37)/Movie Recorded Pixels (p.37)。上表去掉页码引用。）

**Detailed 示例值（p.16–17 图 + txt 1271–1533）**：1/2000、F2.8、ISO 1600、+1.5、5000K、55.0mm、05/05/2015、10:30、100-0001 等（Still pictures）；Movies 另有 10'10" 等。

**Histogram Display 字段原文（1–14；txt 1457–1486；切换说明 txt 1373–1374）**：
1 Histogram (Brightness)；2 Switch RGB histogram/Brightness histogram；3 Protect setting；4 Card slot number in use；5 Folder number-File number；6 Save RAW Data；7 File Format；8 Shutter speed；9 Aperture value；10 Sensitivity；11 EV Compensation；12 Histogram (R)；13 Histogram (G)；14 Histogram (B)。
- 切换："Use AB to switch between the brightness histogram and RGB histogram."（txt 1373–1374）。示例值：1/2000、F2.8、200、+0.3、100-0001；画面下/中部为亮度直方图或 RGB 三直方图（p.17 图 m47_routea_p17_histogram.png）。

### 2.4 D：Menu（PDF p.21 / 印刷 19；菜单表 PDF p.22–28 / 印刷 20–26）

- 进入（txt 1729–1730 "Menus / Press F."；txt 1791 "Using the Menus"；txt 1871–1886）：Press F to display the first tab of most appropriate menus...；Use AB to select an item.、Use R to switch between menu tabs.、Press F to exit the menu screen.、Press D to display the pop-up menu.、Press E to confirm the selected item.、Press F to cancel the pop-up menu.、Use Q to change the menu category.。
- 页签格局（菜单表标题/编号，txt 1893–2615）：A1–A4（Rec. Mode）、B1–B2（Playback）、C1（Movie）、D1–D4（Set-up）、E1–E4（Custom Setting）。手册 p.21 截图顶部还有类别图标行和 1 2 3 4 页签；底部软键为 MENU Exit / Cancel / OK。
- 布局示意（p.21 页图 m47_routea_p21_menu_page_hi.png）：全屏菜单窗口；顶行类别图标+页签；下面是条目列表（左：条目标题；右：当前值；选中项反白并带子菜单箭头）；底部软键。弹出子菜单是叠加列表（如 Image Capture Settings 下列 File Format / JPEG Recorded Pixels / JPEG Quality / RAW File Format）。
- 截图示例条目（p.21 顶部窗口）：Memory Card Options、Image Capture Settings、AF Assist Light、Digital Filter、HDR Capture、Pixel Shift Resolution（另有滚动后的 Lens Correction、D-Range Settings、ISO AUTO Setting、High-ISO NR、Slow Shutter Speed NR、Program Line、GPS 等）。完整菜单项见 PDF p.22–28；不建议本轮整屏复刻。

### 2.5 E：其它候选（简述）

- **Electronic Level / Electronic Compass / Display Off**：不是独立入口，是 A 屏的 3 个选项（PDF p.15 / 印刷 13，txt 1011–1023、1029–1035、1047–1060）。Electronic Level 示意画面：深色圆角屏、中间圆形水平泡 + 十字线，底部横条水平仪（0° 可选），右侧竖条；示例 "Tilted 1.5° to the left (yellow)"、"Vertically level (green)"；超范围标红。Electronic Compass：N 36°45.410'、W140°02.000'、89m、05/05/2015、10:00:00、罗盘圈 0°。可作为 A 屏之后的两个轻量小屏。
- **竖直状态屏/控制面板**：PDF p.15（印刷 13），txt 1061–1068："When the camera is rotated to the vertical position, the status screen and control panel are displayed in a vertical position. To not display images in the vertical position, set [Auto Screen Rotation] to S (Off) in [LCD Display] of the D1 menu. (p.24)"。属已落地两屏的「旋转/竖屏版式」打磨项，不是新屏；页图 p15 右侧有竖持状态屏示意（1/250、F5.6、1600、AWB 等）。
- **Viewfinder**（PDF p.18 / 印刷 16，txt 1555–1620）：19 字段，"When shooting with the viewfinder, the following information appears in the viewfinder."（txt 1540–1541）→ 光学取景器内叠加，不是背屏，不属路线 A 的下一背屏。
- **LCD Panel**（PDF p.19 / 印刷 17，txt 1640–1708）：19 字段肩屏（Shutter speed、Aperture value、Sensitivity/EV、Battery、GPS 等）；不属于背屏；若已有肩屏绘制可另行对照。
- **Playback Mode Palette**（PDF p.68 / 印刷 66，txt 5713–5812）：回放中按 B 调出的编辑面板（14 个功能：Image Rotation、Digital Filter、Color Moiré Correction、Resize、Cropping、Index、Protect、Slideshow、Save as Manual WB、Save Cross Processing、RAW Development、Movie Edit、Image Copy、Eye-Fi Image Transfer）；入口 B 不在现有 6 键，且是回放编辑功能，不建议本轮做。

---

## 3. 现有 k3ii/ui/realscreen.py 对照审计

审计对象：realscreen.py（252 行）、tests/test_ui_realscreen.py（56 行）、m45_realscreen_and_clicks.md。未运行测试；以下基于源码逐行阅读与手册对照（截图见 §5）。

### 3.1 页码/caption 标注（P1，文案问题但会误导核对）

- realscreen.py:5 写 "PDF p.12–13「Monitor Display / Status Screen」：26 个字段 + 示意画面"：PDF p.13 实际是 Live View（印刷 11），Status Screen 的 26 字段在 PDF p.12（印刷 10）；建议拆成 PDF p.12（印刷 p.10）+ 若提 p.13 则写 Live View。
- CAPTION（line 32）"按官方手册 p.12 版式复刻"：p.12 是 PDF 页序；建议 "印刷 p.10（PDF p.12）"。CAPTION_PANEL（line 35）同理改 "印刷 p.12（PDF p.14）"。run_ui.py:100-102, 177-178 与 README/入口文档同口径需同步（本轮不改）。
- render_panel 画面右上角 "1-28 = manual p.14"（line 185）建议改 "1-28 = manual print p.12 / PDF p.14"；且这行是**宿主注释**，不在手册控制面板画面内（手册的『Control Panel』是页标题，不是屏内标题）；当前 _text(d,(8,4),"Control Panel",17)（line 184）同样是宿主加的标题。若保留，建议加 "(host label)" 或在 caption 说明。
- STANDBY_EXAMPLE 注释（line 58）"手册 p.12 状态屏画面上的示例值"：页序正确（PDF p.12 = 印刷 10），建议双标。

### 3.2 STATUS_ITEMS（lines 38–46）：26 项数量对，2 处截短，其余去页码后一致

| # | 手册原文（txt 564–629，去页码） | 代码 | 判定 |
|---|---|---|---|
| 1 | Exposure Mode | Exposure Mode | ✓ |
| 2 | AE Lock | AE Lock | ✓ |
| 3 | Digital Filter/HDR Capture/Pixel Shift Resolution | Digital Filter/HDR/Pixel Shift | ✗ 截短（丢 Capture/Resolution；HDR 缩写） |
| 4 | Wireless LAN status | Wireless LAN status | ✓ |
| 5 | GPS positioning status | GPS positioning status | ✓ |
| 6 | Shake Reduction/Horizon Correction | Shake Reduction/Horizon Correction | ✓ |
| 7 | Battery level | Battery level | ✓ |
| 8 | E-dial guide | E-dial guide | ✓ |
| 9 | Shutter speed | Shutter speed | ✓ |
| 10 | Aperture value | Aperture value | ✓ |
| 11 | EV Compensation/Exposure Bracketing | EV Compensation/Exposure Bracketing | ✓（去页码后一致） |
| 12 | EV bar scale | EV bar scale | ✓ |
| 13 | Sensitivity | Sensitivity | ✓ |
| 14 | AE Metering | AE Metering | ✓ |
| 15 | Focus Method | Focus Method | ✓ |
| 16 | Card slot number | Card slot number | ✓ |
| 17 | File Format | File Format | ✓ |
| 18 | Image storage capacity | Image storage capacity | ✓ |
| 19 | Flash Exposure Compensation | Flash Exposure Compensation | ✓ |
| 20 | White Balance fine-tuning | White Balance fine-tuning | ✓ |
| 21 | Drive Mode | Drive Mode | ✓ |
| 22 | White Balance | White Balance | ✓ |
| 23 | Focusing area (AF point) | Focusing area (AF point) | ✓ |
| 24 | Custom Image | Custom Image | ✓ |
| 25 | Flash Mode | Flash Mode | ✓ |
| 26 | Operation guide, and number of shots during Multi-exposure, Interval Shooting or Interval Composite | Operation guide | ✗ 只留第一段（丢 Multi-exposure / Interval Shooting / Interval Composite 张数语义；txt 620–625） |

**建议**：STATUS_ITEMS[2] = "Digital Filter/HDR Capture/Pixel Shift Resolution"；STATUS_ITEMS[25] = "Operation guide, and number of shots during Multi-exposure, Interval Shooting or Interval Composite"；若担心 UI 太长，另存 STATUS_SHORT 显示名与 STATUS_ITEMS 手册原文分离，并加 golden 测试断言 26 项原文。

### 3.3 PANEL_ITEMS（lines 48–56）：与手册 28 项严重不符（P0）

手册 28 项依据：PDF p.14 / 印刷 p.12，txt 805–992（且 p.14 页图 m47_routea_p14_panels_all.png 显示 3 种模式面板）。逐项：

| 手册# | 手册原文（去页码；txt 行） | 代码当前槽位(1-based)/文本 | 判定 |
|---|---|---|---|
| 1 | Function name (805–806) | 1 Function name | ✓ |
| 2 | Setting (809–810) | 2 Setting | ✓ |
| 3 | Card slot number (815) | 3 Card slot number | ✓ |
| 4 | Number of recordable still pictures/Movie recordable time (817–819) | 4 Recordable pictures | ✗ 截短 |
| 5 | ISO AUTO Setting (826–827) | 5 ISO AUTO Setting | ✓ |
| 6 | Highlight Correction (828–830) | 6 Highlight Correction | ✓ |
| 7 | Shadow Correction (836–838) | 7 Shadow Correction | ✓ |
| 8 | Digital Filter (843–844) | 8 Digital Filter | ✓ |
| 9 | HDR Capture (845–846) | **10** HDR Capture | ✗ 顺序与 10 对调 |
| 10 | Pixel Shift Resolution (847–849) | **9** Pixel Shift Resolution | ✗ 顺序与 9 对调 |
| 11 | High-ISO NR (807–808) | — | ✗ 漏 |
| 12 | Slow Shutter Speed NR (811–813) | — | ✗ 漏 |
| 13 | Distortion Correction (820–822) | — | ✗ 漏 |
| 14 | Peripheral Illumination Correction (823–825) | — | ✗ 漏 |
| 15 | AF Assist Light (831–832) | — | ✗ 漏 |
| 16 | AF Mode/Contrast AF (833–835) | 16 AF Mode | ✗ 截短（丢 /Contrast AF） |
| 17 | Focusing area (AF point)/Focus Peaking (839–842) | 17 Focusing area (AF point) | ✗ 截短（丢 /Focus Peaking） |
| 18 | Memory Card Options (850–852) | 18 Memory Card Options | ✓ |
| 19 | File Format (968–969) | 19 File Format | ✓ |
| 20 | JPEG Recorded Pixels and Quality Level/Movie Recorded Pixels (972–976) | 20 JPEG Recorded Pixels + **21** Movie Recorded Pixels | ✗ 拆成 2 槽；丢 and Quality Level |
| 21 | Shake Reduction/Movie SR (984–986) | 22 Shake Reduction | ✗ 截短（丢 /Movie SR）；槽位后移 |
| 22 | AA Filter Simulator (991–992) | — | ✗ 漏 |
| 23 | Exposure Setting (970–971) | 23 Exposure Setting | ✓（槽位碰巧对上） |
| 24 | Recording Sound Level (977–979) | 24 Recording Sound Level | ✓ |
| 25 | Playback Sound Volume (980–981) | 25 Playback Sound Volume | ✓ |
| 26 | Framerate (982–983) | 26 Frame rate | △ 拼写/分写不同（手册 Framerate） |
| 27 | Current date and time (987–988) | 27 Current date and time | ✓ |
| 28 | Destination (989–990) | 28 Destination | ✓ |
| —（非面板项） | — | **11 Drive Mode / 12 Flash Mode / 13 White Balance / 14 Custom Image / 15 Focus Method** | ✗ 混入 5 项：前 4 个是 PDF p.20（印刷 18）Direct Keys（txt 1731–1743），Focus Method 是状态屏 #15（txt 570–571）；都不在 p.14 的 28 项名单 |

**核对计数**：手册 28 项中代码严格原文命中 14 项（1,2,3,5,6,7,8,18,19,23,24,25,27,28）；截短但仍可辨 4 项（4,16,17,21）；#26 拼写差 1 项；顺序错 2 项（9,10）；漏 6 项（11,12,13,14,15,22）；非面板混入 5 项；#20 拆成 2 槽。最终仍 len == 28（tests/test_ui_realscreen.py:53-56 只断言数量），所以测试全绿也发现不了。

**建议的 28 项修正名单**（可直接替换 PANEL_ITEMS，去页码；如需显示名短版另建映射）：

    MANUAL_PANEL_28 = (
        "Function name", "Setting", "Card slot number",
        "Number of recordable still pictures/Movie recordable time",
        "ISO AUTO Setting", "Highlight Correction", "Shadow Correction", "Digital Filter",
        "HDR Capture", "Pixel Shift Resolution", "High-ISO NR", "Slow Shutter Speed NR",
        "Distortion Correction", "Peripheral Illumination Correction", "AF Assist Light",
        "AF Mode/Contrast AF", "Focusing area (AF point)/Focus Peaking", "Memory Card Options",
        "File Format", "JPEG Recorded Pixels and Quality Level/Movie Recorded Pixels",
        "Shake Reduction/Movie SR", "AA Filter Simulator", "Exposure Setting",
        "Recording Sound Level", "Playback Sound Volume", "Framerate",
        "Current date and time", "Destination",
    )

（来源：txt 805–992；上面 3.3 表每项已列行号。）

### 3.4 渲染与版式偏差

**Status Screen（render_status, lines 116–177）对照 PDF p.12 大图**（裁剪 m47_routea_p12_status_full_hi.png / ..._top_hi.png / ..._bottom_hi.png）：
- 示例值出处核验：STANDBY_EXAMPLE（lines 59–64）的 P / USER1 / HYPER / 1/4000 / F 5.6 / 12800 / AUTO / +1.0 / SPOT / AF.S / AWB / RAW 12345 / JPEG 12345 / 2000 均能在 p.12 大图读到 → **确系手册示意**，不是机内状态；但 "wb_fine": "WB G1 A1" 手册图上为 WB G1A1（WB 是徽标，G1A1 连写），建议改 "G1A1" 或 "WB G1A1"（视是否保留 WB 文字）。
- 手册顶栏右起实际为：**Wi-Fi 图标 → GPS/LOG 图标（GPS 在上、LOG 在下）→ (SR) ON 图标 → 电池**。代码 top-right（lines 126–129）是 LOG、GPS 两个文本 → wifi → battery，顺序与形式不同，且**没有 Shake Reduction/Horizon Correction（#6）的 ON 图标**。建议：把 LOG/GPS 合并/换序，补 #6 图标。
- 字段可见性缺口：render_status 中**找不到**与以下手册字段对应的文本/图形：**#2 AE Lock、#6 SR/Horizon Correction、#19 Flash Exposure Compensation（与 #25 Flash Mode 的闪电形共用，无法区分；至少 #19 未独立呈现）、#21 Drive Mode、#24 Custom Image、#26 Operation guide**。其中 #26 在画面底部/软键区通常为拍摄引导，p.12 图上没有醒目标注；若不做需在注释/文档写明「26 项中 N 项仅列名不复刻」。
- 额外元素：line 176 _battery(d, 438, 282, 60) 在右下角又画了一个电池；手册 p.12 底部右侧是**卡/存储图标 + 2000**，没有第二只电池（电池只在右上）。建议删掉或改成卡形图标。
- 电池填充度 pct=80 / 60（lines 103, 129, 176）是宿主绘制参数；手册示意图没有百分比数值，不能当机内电量。建议注释写明。
- EV 条（lines 139–148）：手册刻度写 -5 4 3 2 1（中央三角）1 2 3 4 +5，无 0 字样；代码画 11 根 tick 并显式写 -5/0/+5（lines 146–148）。建议贴手册把 0 换成三角两侧 1 的标签排布（小偏差，可打磨）。
- _dial 弧线（lines 93–100；调用 125/132/135）：手册在快门 1/4000、光圈 F5.6 左侧画弧线，并在 ISO 12800 行左侧也有弧线（e-dial guide 出现在 9/10/13 附近）；代码在 top(106,18)、快门(32,66)、光圈(32,132) 三处，**ISO 行没有**。建议把顶部那处移到 ISO 行或核实该处图符含义后再定。
- 其余近似：2×2 数值块、AF 框 + AF.S、SPOT/AWB/闪光等主体位置与手册大图同区；字体（Arial Bold）、圆角面板、图标细节是宿主近似，caption 已写「宿主绘制」，可保留。

**Control Panel（render_panel, lines 180–204）对照 PDF p.14 三幅截图**（裁剪 m47_routea_p14_panels_all.png）：
- 手册 p.14 不是 4×7 等格：以 6 mode（A 模式）截图为例，编号覆层是：顶两行 [1][3][4] / [2][3][4]；下一行 [5 跨3列][6][7]；再下 **5 列 × 3 行** [8..12] / [13..17] / [18..22]；底部 [27 跨3列][28]。When shooting with Live View 是另一套同编号、图标不同的面板；C mode 是第三套（23,6,7,8,9 / 16,17,15,24,25 / 18,20,26,21 / 27,28），部分 1–28 项不出现。手册也明说 "The items that can be selected vary depending on the current camera setup."（txt 797–798）。
- 因此当前 4 列×7 行等分格 + 每格 -- 是**字段图例/索引表**，不是手册版式复刻；且只有 A 模式，不含 Live View / C 模式两套，也没有选中高亮（手册截图选中项在首行 ISO AUTO Setting/Adjustment Range）。caption「按官方手册 p.14 版式复刻」应降级为「按手册 p.14 的 28 项字段表绘制索引格（非手册版面）」，或按上面 A 模式截图重排。
- 当前代码的对应关系（如 4 列 7 行=28 格、每格编号 1..28、values --）是宿主自定，不能用手册 1–28 的编号解释格子位置；修 PANEL_ITEMS 后编号才与手册字段号一致（但仍不具备手册的跨列布局）。
- 可选打磨：若做真版式，先做 A 模式；重排为「头部两行函数名/设置 + 卡槽/可拍张数」「5 列图标格」「底行日期/目标」；格内放简化图标，值位保留 -- 或手册示例。工作量明显大于只修名单（预计 1.5–3 h，未实测）。

### 3.5 测试覆盖缺口（只提建议，本轮不改）

- tests/test_ui_realscreen.py:53-56 只断言 len(STATUS_ITEMS)==26、len(PANEL_ITEMS)==28 → 无法发现上面 3.3 的错名单。建议新增：assert STATUS_ITEMS == MANUAL_STATUS_26、assert PANEL_ITEMS == MANUAL_PANEL_28（原文对齐后），或至少断言缺失项/顺序；并断言 caption 同时含 PDF 页与印刷页。
- test_disp_toggles_status_and_control_panel（lines 21–34）当前假设两下 KEY8F 回到 status；若加第三态选择屏，该测试需改三下回 status，test_status_screen_renders_manual_example_values 仍可用。
- 其余现有测试（渲染 480×320、info["example_values"] is True、不 import machine、run_ui 有接线）继续适用。

### 3.6 可执行的修改清单（按优先级）

1. **[P0] 修 PANEL_ITEMS** 用 §3.3 的 28 项原文；tests 加 golden 断言。
2. **[P0] 修 caption/注释页码口径**：realscreen.py:5, 32, 35, 58, 185 与 run_ui.py:100-102, 177-178 双标「印刷 p.X / PDF p.Y」；如保留 Control Panel / 1-28 = ... 标题，注明宿主添加。
3. **[P1] 修 STATUS_ITEMS #3、#26 截短**；STANDBY_EXAMPLE['wb_fine'] 改 WB G1A1/G1A1。
4. **[P1] 修 Status 渲染**：补 #2/#6/#19/#21/#24/#26 的图形或明确声明「仅列名」；去掉右下多余电池；顶栏顺序按手册；ISO 行补 e-dial 弧线；EV 条标签按手册。
5. **[P1] Control Panel 版式**：要么按 §3.4 A 模式重排，要么把当前页重新命名为「字段索引示意」并如实标注，不称「版式复刻」。
6. **[P1] 新屏**：见 §4。

---

## 4. 推荐下一屏

### 4.1 主推荐：Shooting Info Display selection screen（取景器 4 选项版）作为第三个 DISP 状态

**为什么是它**
1. **手册流程的下一环**：p.12（印刷 10，txt 510–513）明说按 G 进控制面板、在控制面板显示时再按 G 进选择屏；p.15（印刷 13，txt 999–1001）是选择屏说明。当前主机只有 Status ↔ Control Panel 两态，缺的正是这一步；补上后 Status →（DISP）→ Control Panel →（DISP）→ Shooting Info Display selection →（DISP）→ Status 三态闭环，首选项 Status Screen 也对得上手册示例。
2. **唯一不需要新输入能力的候选**：现有 RealStatusSource.handle_key 已收 KEY8F（DISP）；选择屏只需在该方法再加一态。Live View 要 K、Playback 要 3（都不在 app.py:25 的六键 KEY_ORDER），Menu 要四向+OK（InputBridge 目前只有 6 直读键 + collapse 路径，见交接 §7-2）。用 DISP 继续切页是**宿主演示**，与 m45 现有的 DISP 两页切换同一性质、同一标注强度。
3. **工作量小、可验证**：只改 realscreen.py（新增 1 个渲染函数约 40–80 行 + state 分支 + caption）、tests/test_ui_realscreen.py（改 1 条、加 2–3 条）、文档/入口；估计 0.5–1.5 h（未实测）。
4. **视觉/资料风险低**：唯一需画的画面是 p.12 缩略图（已有 PDF 高分辨率可放）；选项文字全部来自 p.15 表。相比之下 Live View/Playback 的画面主体是实拍图像，模拟器无法提供，只能画占位。
5. **后续扩展顺势**：选择屏的 4 个选项天然是后续 Electronic Level / Electronic Compass / Display Off 的入口；Live View 的两个选项（Standard / No Info）可先作为常量和文字，不先做画面。

**建议的最小实现范围（只显示，不假装交互）**
- 新增 INFO_SELECT_VIEWFINDER = ("Status Screen", "Electronic Level", "Display Off", "Electronic Compass")、INFO_SELECT_LIVEVIEW = ("Standard Information Display", "No Information Display")；渲染用取景器 4 项版（有手册截图依据）。
- render_info_select(width=480, height=320)：底层先 render_status() 作为背景（或压暗），居中圆角浮层；标题 Status Screen（第一项选中）；下方 4 个图标横排（网格/水平仪/斜杠方框/罗盘）；用简单的 PIL 图形，无第三方素材。
- RealStatusSource：page 取 "status" | "panel" | "select"；_render 显式三分支（当前 line 222 render_status() if page == "status" else render_panel() 会把 select 误画成 panel）；handle_key("KEY8F") 三态循环；每个 page 的 caption 分别写清依据。info 里 page/example_values/source 保留；初始仍是 status，example_values=True 不破现有测试。
- 不把 CD/E 做成假选择：不新增/不改 KEY_ORDER，不绑定 KEY90/KEY91 来“移动选中项”（那是无手册依据的宿主行为）。在注释/报告写明「仅复刻显示，选择/确认交互未实现（缺四向键与 OK）」。
- 若想同时留 Live View 选项：只显示文字表/常量即可，**不要**在没有截图依据时宣称 2 选项屏的图标版式按手册复刻。

**可验证点**
- 渲染：render_info_select() 返回 480×320 PIL Image；RealStatusSource(...).page 初始 status；三次 handle_key("KEY8F") 依次为 panel、select、status；其它键（AF/S1/S2/KEY90/KEY91）返回 False。
- 文案：select 页 caption 含「Shooting Info Display」「印刷 p.13（PDF p.15）」「手册示意/宿主绘制/非固件像素」；render_info_select 画面中能读到 Status Screen 与 4 个选项名（或至少标题+4 图标）；常量长度为 4 与 2，且文本与 txt 1005–1045 逐字一致（可做 golden 测试）。
- 回归：现有 test_status_screen_renders_manual_example_values 仍通过；test_realscreen_does_not_touch_machine 仍通过（仍不 import machine/unicorn）；run_ui.py --selfcheck 的 RealStatusSource 捕获初始 status 仍 ok；--realscreen 窗口点击 DISP 三次循环（**需实机窗口目视**，本报告未跑）。
- 自检断言（可选）：tests/test_ui_realscreen.py 增加「KEY8F 三循环 + select 渲染 + 选项原文」；不添加按键/不改 InputBridge。

**诚实边界（必须随实现保留）**
- 这是宿主按 **p.12 缩略图**（印刷 10）+ **p.15 文字表**（印刷 13）画的示意；缩略图很小，浮层位置/图标为近似，不是像素级；手册自己声明示意图可能与实机不同（txt 130–131）。
- 该屏实际由手册的 **G/INFO** 键触发；本机只有 KEY8F（固件开关名 DISP）。DISP 与手册 INFO/G 是否同一键**未经实机证实**（m45 边界 3）；DISP 第三次切到选择屏是 **宿主界面行为演示**，不是固件行为。
- 选项只有标签；Electronic Level / Electronic Compass / Display Off 的实际画面未实现。选择/确认（C/D/E）未实现。
- 状态屏仍在底层露出仅是 p.12 缩略图所见（示例为取景器模式）；不能据此推断 Live View 模式下的选择屏布局。

### 4.2 不推荐现在做的（及何时做）

- **Live View（PDF p.13 / 印刷 11）**：信息量最大、最像「下一块真机屏」，如果目标必须是“新增一块内容厚的屏”，它排第一。但：① 入口 K 不在现有 6 键（app.py:25），要么给 KeyPad/InputBridge 加键，要么用宿主演示方式进入（须如实标注非手册按键路径）；② 画面主体是实拍 Live 画面，模拟器没有相机输入，只能画占位背景并标「画面示意」；③ 26 字段叠层排布工作量 2–4 h+（未实测）。建议在 P0 修复 + 选择屏之后，作为下一里程碑；先定入口方案再动手。
- **Playback（PDF p.16–17 / 印刷 14–15）**：需要「已拍图像」作为画面主体（模拟器目前无拍摄链路可提供），且 5 种回放模式、Detailed 50 字段、Histogram 14 字段、另 1 张选择屏；入口 3 不在六键。估计 4–8 h，暂不推荐。
- **Menu（PDF p.21 / 印刷 19）**：入口 KEY90（MENU）恰好在六键内，但课题目的是菜单导航（四向+OK+Q/R），当前 InputBridge 没有矩阵键/OK；且完整菜单表跨 7 页。估计先要输入层工作，本轮不做。
- **Playback Mode Palette / LCD Panel / Viewfinder / 竖直版式 / Electronic Level/Compass**：分别需 B 键/不属背屏/属选择屏选项/是旋转打磨；见 §2.5。

---

## 5. 本次读过的资料与生成的临时裁剪（便于复核）

- 只读：_analysis/m45_realscreen_and_clicks.md、k3ii/ui/realscreen.py、tests/test_ui_realscreen.py、run_ui.py（相关段）、k3ii/ui/app.py（KEY_ORDER / _on_key 相关）、docs/PENTAX-K3II-迁移交接-2026-12-16.md（§7）、_analysis/refs/k-3-2.txt（行 130–131、404–447、495–1886、1893–2615、3189–3330、5685–5816 等段）、_analysis/refs/pages/p12–p17, p20, p21.png（经 read_image 看过）。
- 临时脚本（可删）：_analysis/m47_routea_crop_pages.py、m47_routea_crop_hi.py、m47_routea_crop_hi2.py、m47_routea_crop_hi3.py。
- 临时裁剪（可删，均在 _analysis/，m47_routea_ 前缀）：m47_routea_p12_status_annot.png、p12_standby_trio.png、p12_status_full_hi.png、p12_status_top_hi.png、p12_status_bottom_hi.png、p12_status_screen_hi.png、p13_liveview_top.png、p13_liveview_full_hi.png、p13_liveview_screen_hi.png、p14_panels_all.png、p15_selection_left.png、p15_selection_right.png、p15_selection_screen_hi.png、p16_playback_top.png、p16_playback_select_hi.png、p16_detailed_still_hi.png、p17_histogram.png、p21_menu_page_hi.png。另有一个坐标失准的 m47_routea_p12_callout_numbers_hi.png（未用于结论）。
- 未做/未跑：未运行 pytest / check_all / run_ui（尊重“全量测试正在跑”）；未开窗口实测；未改 realscreen.py、tests/、run_ui.py 或任何文档；_analysis/m47_routea_manual_next.md 为本任务唯一交付文档。
- 诚实边界：p.13 的 15 Histogram 具体引线位置、p.14 三套面板逐图标对应、p.12/p.14 缩略图内小字为页图判读；凡未由 txt 明文的，均已在正文标「据页图」或「需放大确认」。示例值全部为手册示意，不是机内测量。
