# m108 · v35.0 Phase B：realscreen 宿主演示菜单 P2（5 类 14 页签只读目录 + Playback MENU + 只读组子页）

> 2026-12-20（本机 00:01 起长程目标）。基线 `dbddfe8`（v35 计划 doc）/ 软件基线 `ce25737`（634 tests）。
> 本轮性质：宿主界面演示扩展；**不改固件/镜像/检查点/引擎/结案逆向基线/默认像素 hash**；非真机菜单树、非固件像素、非实时相机设置。

## 1. 目标与交付

- Phase B：把 v34.0 的 P1（顶部 6 示例行 + Image Capture Settings 4 行）扩为手册「Menu List」印刷 p.20–26（PDF p.22–28）的 5 类 14 页签只读目录；根页 4WL/4WR 切页签；其余行至少给只读/无子页提示；Playback 内 MENU 的进入/退出规则；条件具备时 Playback 菜单。
- 实现结果：5 类 14 页签（A1–A4/B1/C1/D1–D4/E1–E4）；**91 顶层行 + 60 组内行**；根页 4WL/4WR 跨类别循环；13 个只读 detail 组 + 1 个可调子菜单；Playback 内 MENU 从 B1 起并恢复原回放页；旧屏像素/行为不变。
- 交付文件：`k3ii/ui/hostmenu.py`（重写扩展）、`k3ii/ui/realscreen.py`（render_menu/状态机/help/info/caption）、`run_ui.py`、`README.md`、`tests/test_ui_hostmenu.py`、`tests/test_ui_realscreen_menu.py`、`tests/test_ui_realscreen.py`、`docs/PENTAX-K3II-*-v35.0-2026-12-20.md`、`_analysis/m106_manual_menu_p2_extract.md`（子代理）、`_analysis/m108_v35_menu_p2.md`（本文件）。

## 2. 手册数据核对（m106，PDF 渲染页优先）

### 2.1 数据表

- 子代理 `catalog-extractor` 读取 `_analysis/refs/k-3-2.txt`（1889–2622 行）并用 PyMuPDF 渲染 PDF p.22–28 逐页核对，产出 `_analysis/m106_manual_menu_p2_extract.md`（只读分析；唯一写入该文件）。主代理另渲染 p25/p27 图像复查：p27 的 Custom Setting 表边栏在渲染图上形似 `C1`，而文本层/正文 ToUnicode 为 `E1`（p41 fitz 文本 `E1 menu`）。
- 文本层陷阱（不作为数据依据）：Exposure Mode 默认印刷 P、txt 得 G；U1/U2/U3 被读 O/P/Q；E-Dial 的 Tv/Av/P LINE 等被读成 I/J/GLINE；列顺序/跨栏合并错乱。
- 采用层级（按渲染页）：
  - **A1** 7 顶层：Exposure Mode(*1, P)、Memory Card Options(*2, Sequential Use)、Image Capture Settings(group 4：File Format/JPEG Recorded Pixels/JPEG Quality/RAW File Format)、AF Assist Light(*2, On)、Digital Filter(*2, No Filter)、HDR Capture(group 3：HDR Capture Off/Exposure Bracket Value +/-2EV/Auto Align On)、Pixel Shift Resolution(*2, Off)。总子项 4+3=7。
  - **A2** 7 顶层：Lens Correction(group 4：Distortion Correction Off/Peripheral Illumin. Corr. Off/Lat-Chromatic-Ab Adj On/Diffraction Correction On)、D-Range Settings(group 2：Highlight Correction Auto/Shadow Correction Auto)、ISO AUTO Setting(ISO 100 to ISO 3200/Standard)、High-ISO NR(Auto)、Slow Shutter Speed NR(Auto)、Program Line(Normal)、GPS(group 4：GPS Logging 15sec./1hr./SD1/ASTROTRACER Off/Calibration -/Additional Settings On/On)。子项 10。
  - **A3** 6 顶层：Live View(group 6：Contrast AF Face Detection / Focus Peaking Off / Grid Display Off / Histogram Display Off / Highlight Alert Off / Composition Adjust. Off)、Electronic Level(group 2：Viewfinder Off / Live View On)、Horizon Correction(Off)、AA Filter Simulator(Off)、Shake Reduction(On)、Input Focal Length(35mm)。子项 8。
  - **A4** 6 顶层：Instant Review(group 6：Display Time 1sec./Zoom Review On/Save RAW Data On/Delete On/Histogram Display Off/Highlight Alert Off)、Digital Preview(group 4：Zoom Review On/Save Preview Image On/Histogram Display Off/Highlight Alert Off)、E-Dial Programming(group 13：12 模式行 + Rotation Direction)、Button Customization(group 3：RAW/Fx Button One Push File Format / AF Button Enable AF1 / Preview Dial Optical Preview)、Memory、Save USER Mode。子项 6+4+13+3=26。
  - E-Dial 12 模式行默认三元组（前/后拨轮/M 键；`->P`、`P LINE` 为渲染页箭头/P LINE ASCII 归一）：P `Tv, Av, ->P`；Sv `-, ISO, -`；Tv `Tv, -, -`；Av `-, Av, -`；TAv `Tv, Av, P LINE`；M `Tv, Av, P LINE`；B `-, Av, -`；X `-, Av, -`；`[movie-camera icon] P` `-, -, -`；`[movie-camera icon] Av` `-, Av, P LINE`；`[movie-camera icon] TAv` `Tv, Av, P LINE`；`[movie-camera icon] M` `Tv, Av, P LINE`；Rotation Direction `Rotate Right`。最后四个图标模式行不擅自展开官方模式名。
  - **B1** 6 顶层：Slideshow(group 4：Display Duration 3sec./Screen Effect Off/Repeat Playback Off/Auto Movie Playback On)、Quick Zoom(Off)、Highlight Alert(Off)、Auto Image Rotation(On)、Protect All Images、Delete All Images。子项 4。无 B2。
  - **C1** 7 顶层：Exposure Setting(Program AE)、Memory Card Options(SD1)、Movie Capture Settings([FullHD]/30p)、Recording Sound Level(Auto)、Digital Filter(No Filter)、HDR Capture(Off)、Movie SR(On)。无 C2。
  - **D1** 7 顶层：Language/W(ASCII 占位；印刷 Language/言語, English)、Date Adjustment(01/01/2015)、World Time(Hometown)、Text Size(Standard)、Sound Effects(Volume 3/All On)、LCD Display(group 3：Guide Display On/Auto Screen Rotation On/Display Color 1)、LCD Display Settings(0)。子项 3。
  - **D2** 7 顶层：USB Connection(MSC)、HDMI Out(Auto)、Folder Name(Date)、Create New Folder、File Name(IMGP/_IMG)、File No.(group 2：Sequential Numbering On/Reset File Number -)、Copyright Information(Off)。子项 2。
  - **D3** 5：Flicker Reduction(50Hz)、Auto Power Off(1min.)、Select Battery(Auto Select/Auto-detect)、Wireless Memory Card、Reset。
  - **D4** 6：Pixel Mapping、Dust Alert、Dust Removal、Sensor Cleaning、Format、Firmware Info/Options。
  - **E1** 7：1. EV Steps(1/3 EV Steps)、2. Sensitivity Steps(1 EV Step)、3. Meter Operating Time(10sec.)、4. AE-L with AF Locked(Off)、5. Link AE and AF Point(Off)、6. Auto EV Compensation(Off)、7. Bulb (B) Mode Options(Type1)。
  - **E2** 7：8. Bracketing Order(0 - +)、9. One-Push Bracketing(Off)、10. WB Adjustable Range(Fixed)、11. WB When Using Flash(Auto White Balance)、12. AWB in Tungsten Light(Strong Correction)、13. Color Temperature Steps(Kelvin)、14. Superimpose AF Area(On)。
  - **E3** 7：15. AF.S Setting(Focus-priority)、16. 1st Frame Action in AF.C(Release-priority)、17. Action in AF.C Continuous(Focus-priority)、18. Hold AF Status(Off)、19. AF with Remote Control(Off)、20. Color Space(sRGB)、21. LCD Panel Illumination(High)。
  - **E4** 6：22. Save Rotation Info(On)、23. Save Menu Location(Reset Menu Location)、24. Catch-in Focus(Off)、25. AF Fine Adjustment(Off)、26. Using Aperture Ring(Disable)、Reset Custom Functions。
- 类别合计：Rec 26 顶层/51 组内；Playback 6/4；Movie 7/0；Set-up 25/5；Custom 27/0；总计 **91/60**。

### 2.2 初始实现→m106 纠正（记录以免回潮）

- 初版仅凭 txt 顺序曾误设：A3 `Composition Adjust.` 当顶层（实际在 Live View 组第 6）；A4 `Rotation Direction` 当顶层且 E-Dial 无子项（实际均在 E-Dial Programming 下，共 13）；D1 只有 5 顶层、缺 LCD Display 组与 LCD Display Settings（实际 7，LCD 组 3）；A1 HDR Capture 无子项（实际组 3）。
- 纠正后：全部按 PDF 渲染页层级；hostmenu 测试 12 个（含 91 行遍历分类：1 submenu/13 detail/77 notice；m106 类别计数与 E-Dial 13 行回绕；只读不写 HostParams）；realscreen_menu 11 个（含 E-Dial 13 行窗口、D1/A1 HDR 的 detail 渲染、Playback MENU、help、PNG 往返）。
- **口径保留与明示**：A1 根页值仍沿用 P1 宿主口径（Memory Card Options `1`、AF Assist Light `ON`、Digital Filter `OFF`、HDR Capture `OFF` 或 HostParams filter `HDR AUTO`、Pixel Shift `OFF`、capture HostParams `RAW 24M`）；Exposure Mode 改显示手册默认 `P`；C1 Movie Capture Settings 显示 `[FullHD]/30p`；`Language/W` ASCII 占位；长句/纯动作默认 `-`；Custom E1–E4 保留项目既有口径并记录字形异常；图标默认以 ASCII 描述，不声称逐像素/逐字全文复刻。

## 3. 实现细节

### 3.1 hostmenu.py

- 数据：`CATEGORIES`（5 类，glyph 0–4）、`MENU_TABS`（14 页签，含 category/ordinal/title/pages/items）、`MENU_TAB_ORDER`（A1–A4→B1→C1→D1–D4→E1–E4）；`ROOT_ITEMS=A1_ITEMS`（7）；`SUBMENU_ITEMS` 不变（4）。所有屏幕文本 ASCII；`Language/W` 已是 ASCII 占位。
- 模型：`HostMenuModel(layer=ROOT_LAYER, root_index=0, sub_index=0, tab='A1')`；`switch_tab(delta)` 仅 root 允许、按扁平 14 页签循环、重置 root_index/notice；`move()` 三态循环并清提示；`enter()` root：submenu→`image_capture`、有 children→`detail`、否则 `notice`；子菜单确认回 root；detail 返回 `readonly` 提示并留在 detail；`back()` 子页/detail→root，root→exit；`adjust()` 子菜单改 3 HostParams/RAW 提示；detail 给 `NOTICE_READ_ONLY_MOVE` 返回 False 不改值；root 返回 False。
- 只读助手：`tab_values`（A1 用 `root_values`，其它默认/组子项数）、`detail_children/detail_values`、`category_for_tab`、`item_default_display`；新增 `LAYERS`、`DETAIL_LAYER`、`NOTICE_READ_ONLY_ROW/CHILD/MOVE`。

### 3.2 realscreen.py

- `render_menu(..., tab_code='A1', detail_item_id=None, detail_index=0)`：验证 layer/tab/detail parent；root 顶层 5 类图标当前类别高亮 + 当前类别页签数 1–4 + 标题 `Category ordinal/count`；top-level 最多 7 行（≤6 行用 29px 行高，7 行用 25px）；值右对齐并按可用宽 ASCII `...` 裁剪；有子项/子菜单行带 ▶。submenu 仍 4 行（Image Capture Settings）。detail 只读标题+`read-only` 标签，最多 7 行窗口（13 行 E-Dial 可滚，选中强制可见；`rows a-b/n` 提示）。footer 两行固定边界说明。
- `RealStatusSource`：`_menu_values` 返回当前页签值表 + 子菜单值表；`_render('menu')` 传入 `tab_code/detail_item_id/detail_index`；`_handle_menu_key`：4WU/4WD 移动；4WOK enter；4WL/4WR 在 root `switch_tab`，在子菜单/只读页 `adjust`（只读提示）；KEY90 `back`，exit 时 `_restore_origin_caption()`（panel 按变体、pb_detail 按 movie/still、其余按 CAPTIONS）；`handle_key` 中 KEY90 对全部页面（含 `pb_*`）进入菜单：`before_menu=page`，非 Playback 用 `HostMenuModel(tab='A1')`，Playback 用 `HostMenuModel(tab='B1')`。
- `SOURCES['menu']`/`CAPTION_MENU`/`menu_scope` 更新为 P2（含手工表页码、91+60、E-Dial 12 行说明、只读边界、非实时设置）；`key_help_text` 菜单根页/submenu/detail 与各 Playback 页说明补 MENU；info 新增 `menu_tab/title/ordinal/count/category/pages/total/root_row_count/detail_parent/parent_label/detail_selected/detail_item/detail_rows/detail_values` 等；旧字段 `menu_layer/root_selected/root_item/sub_item/root_values/submenu_values/notice/menu_kind/menu_scope` 保留。
- 顶层模块 docstring 更新 P2；仍只直接 import PIL/stdlib/hostparams/hostdials/hostmenu（AST 白名单测试通过）。

### 3.3 交互决策

- 根页 4WL/4WR 跨类别切 14 页签，代替真机 Q/R（键条没有 Q/R；全部在 help/legend/README 标注宿主替代）。切页签重置首行/清提示；子菜单/只读页不切页签，MENU 回 root 后再切。
- 只读 detail 的 4WL/4WR/4WOK 都保留按键被接住（返回 True）并给通知，不静默吞键；不改变任何 HostParams。
- Playback 内 MENU 进入菜单默认 B1（“最合适的菜单”= Playback 分类）；退出恢复原回放页、caption（Still/Movies/Histogram/selection 等）、`_pb_*` 选择/翻页/媒体状态。Playback 的其它键（DISP/4WL/4WR/4WOK/PLAY/LIVE/KEY91）语义不变。

## 4. 测试与验证

- `tests/test_ui_hostmenu.py`：**12 tests**（EXPECTED_TABS 全标签 golden、ASCII/唯一 id、91/60 统计、m106 类别计数、root/sub/tab/detail 值表、**13 个只读组 60 行标签+默认值全 golden**、E-Dial 13 行回绕只读、14 页签循环/重置 + `switch_tab` 归零 sub/detail、91 行分类 1/13/77、detail 只读、`capture` 不作 detail 父项、子菜单三 HostParams/RAW 提示、只读不改变 HostParams）。
- `tests/test_ui_realscreen_menu.py`：**13 tests**（14 页签渲染与取模/校验、detail 渲染含 13 行窗口/非法参数/capture 拒绝、`_menu_window` 纯函数与 `rows 7-13/13` 提示捕获、子菜单渲染/校验、四页+Playback 进入退出与原像素、Playback B1/movie caption/浮层恢复、根页 info/导航/只读提示、跨类别切页签全部 14 页、子菜单改值/确认/取消、A2/A4 只读 detail 流程无副作用、panel 改值后缀恢复、P2 帮助 + legend 专项断言、PNG 往返确定性）。
- `tests/test_ui_realscreen.py`：更新 `test_play_enters_playback_and_returns_to_origin`（Playback MENU 现进 B1）；BFS 测试改为非菜单态 BFS + 13 来源等价类 MENU 进入/退出验证（原因见 §5；避免来源态×菜单内部态乘积导致超时）。
- 计数（reviewer 修复后）：全仓 collect **648**（634+14）；源 `def test_` **634**；19 UI focused **156 passed（8.69s，-p no:cacheprovider）**；`test_ui_hostmenu + test_ui_realscreen_menu` **25 passed**；+session 17 passed（最终 gate 见 §8）。
- 隐藏 Tk smoke（**本地未入库脚本/日志**，`.gitignore` 忽略 `_analysis/refs/` 与 `_analysis/*.txt`；关键断言记录于此，clean clone 无法直接重放）：
  1. `_analysis/refs/v35_menu_click_smoke.py`：hidden Tk + 真 TkApp；**直接调用 `app._on_key_click(SimpleNamespace(x,y))`**（hit_test→_press_key→handle_key→capture；**不是 Tk 事件绑定**）；PASS，日志 `_analysis/m108_v35_click_smoke.txt`。
  2. `_analysis/refs/v35_menu_event_smoke.py`：**可见 Tk**（非 withdraw）窗口；`app.key_canvas.event_generate('<Button-1>', x=..., y=...)` 走 Tk 绑定路径；同一完整菜单旅 PASS，日志 `_analysis/m108_v35_event_smoke.txt`。**仍不是 OS 鼠标/物理键盘输入**（真实系统输入 smoke 留 Phase C）。
  - 覆盖：13 键两行布局（7+6，640×132 内）、A1 Exposure P→capture→submenu 改像素 14M/24M→4WOK confirm→4WL 回绕 E4、E4→A2 Lens 只读 detail 不写 HostParams、A4 E-Dial 4WD 到行→13 行窗口→4WU 回绕 Rotation Direction→只读提示、Playback MENU→B1→Slideshow detail→退出恢复 pb_std caption、帮助 P2 标题/退出恢复状态屏帮助。
- 视觉：`_analysis/refs/v35_menu_p2_visual.py` 生成 `v35_menu_p2_sheet.png`（A1/A3/A4/D1 root、E-Dial readonly index 12、Image Capture submenu），人工看图确认页签高亮/类别图标/7 行窗口/右列 fit；正式图归档 `docs/images/k3ii-v35-menu-*.png`（8 单图 + 接触表，接触表 sha256 前缀 `1cfb91ff8d23`）。

## 5. 问题、失败与调整记录（自主推进）

- **BFS 超时**：扩展 BFS state 后首次运行 >120s 超时（也杀过残留测试作业）。写 `_v35_bfs_profile.py` 8s 剖面：seen 196,059（菜单 180,852）→ 根因=对每个可达来源态展开完整 14 页签菜单内部态（来源态×~131）。改为 BFS 不展开 KEY90，按 (page, panel_variant, pb_detail_kind) 取可达来源等价类（应覆盖 13 类）逐一验证 MENU 入口/退出恢复；之后单测 <~10s 通过。没有降低 caption 覆盖：非菜单态全部枚举，13 来源全检，比较恢复的 page/caption/回放内部状态。
- **手写测试序列错误**：初期测试中漏 `src.capture()` 读旧 PNG、4WD 次数算错（A1 7 行 vs 旧 6 行）、`changed_keys()` 返回 tuple 非 list、`_menu.current_item()` 在 submenu 时不是 root；均按日志修正为正确断言；无放宽 product 行为。
- **数据层级错误**：初版按 txt 行序漏/错 5 处（见 §2.2），m106 子代理 PDF 渲染核对后发现并修正；新增 91/60 计数、类别数、E-Dial 13 行/窗口、D1 LCD、A1 HDR 回归测试。
- **子代理**：`catalog-extractor` 最终产出 m106（运行~17min；发催办后收尾）；`phase-a-scout` 产出 m107（并行只读，不跑模拟器）；`phase-c-recon` 产出 m109（并行只读，发现 P2 初版长 caption/help 超预算）；`reviewer-v35-b` 产出 m108_review_v35_b（0 Blocker / 2 Major / 5 Minor / 3 Nit）。子代理均只写各自输出文件（review addendum 后续追加）。
- **P2 初版布局超预算（m109 发现，已修）**：初版菜单 root `reqW=1240 reqH=1310`（主窗 1034×1293），`CAPTION_MENU` 宽 1220、root helpH 346 → params 被压/长 caption 横切。缩短 caption/root help 并更新 tests token；修后 `_analysis/m108_layout_budget.txt` 实测 **MAX_REQ=1293、MAX_REQ_W=1017、captionW=997、helpH=329**。同期 reviewer M1 指出的旧图例也一并更新并复测（仍 1293/1017/997）。
- **reviewer-v35-b 复核修复（0 Blocker / 2 Major / 5 Minor / 3 Nit）**：
  - Major M1（已修）：`REALSCREEN_KEY_LEGEND` 原为 P1（无 Playback 内 MENU、无根页切页签/只读 detail）；改为 P2 语义并加 legend 专项断言（Playback 内进入 B1、退出回原回放页；根页 4WL/4WR 切 14 页签；4WOK 开子菜单/只读 detail/提示；detail 只读不改值）。
  - Major M2（已修）：报告原误称 click smoke 走 event_generate；现按事实改写（直调 + 另行可见 event_generate smoke），并注明本地 ignored、clean clone 不可重放。
  - Minor M1（已修）：`_restore_origin_caption` panel 分支改用 `panel_host_caption(..., host_params.panel_overrides())`，退出菜单立即恢复「宿主改值格」后缀；新增回归测试。
  - Minor M2（已修）：13 个只读组 60 行标签+默认值全部 golden（EXPECTED_DETAILS）。
  - Minor M3（已修）：新增 `_menu_window(n, sel, max_rows=7)` 纯函数并让 root/detail 共用；测试 6/7/8/13 行、全选中可见、越界、非法参数、`rows 7-13/13` 与 `rows 1-7/13` 提示文本捕获。
  - Minor M4（已修）：`detail_children` 对 submenu 父项返回 `()`；`render_menu(layer=DETAIL_LAYER, detail_item_id='capture')` 抛 ValueError；测试覆盖。
  - Minor M5（已记录）：A1 根值（HostParams，如 HDR AUTO）与 detail 手册默认（HDR Capture Off）可不一致，已写入本报告 §2.2/§6 与入口边界。
  - Nit N1/N2/N3：删 unused imports（MENU_CATEGORIES/ROOT_ITEMS/hostmenu_root_values/item_default_display）；focused 19 文件清单与命令记入收口 §3；`switch_tab` 归零 sub_index/detail_index 并测试。

## 6. 诚实边界 / 未做

- P2 是**宿主演示菜单目录**，不是官方菜单全文复刻：图标型默认/长句/动作默认已摘要或 `-`；语言占位；Custom Setting 字形异常保留既有命名；不冒充真机菜单树/实时设置/固件像素。
- A1 显示值沿 P1 宿主口径，未全部改成手册默认（报告已列，避免把“菜单表默认”误当“相机当前值”）；其它页签的只读值是手册表默认或组子项数，不是实时值。**A1 根页 HDR 显示 HostParams 的 `HDR AUTO`，而只读 HDR detail 显示手册默认 `HDR Capture Off`；根/子值可不一致，分别为宿主示例与手册值。**
- 未改 `fwmenu.py` 的固件字库菜单路径；`--camera/--fwmenu` 仍独立演示/推断边界。
- 未做真实系统鼠标/物理键盘输入（本轮为程序内 hidden/visible Tk smoke；无 CUA 实拍截图；真实系统输入留 Phase C）；屏幕不可点（下方虚拟键）；不宣称相机真实拍摄/菜单。

## 7. 初轮收据（HEAD `a6b2e9e`；被 §8 最终收据取代）

- 提交：`a6b2e9e`（代码+测试+文档初稿；14 files changed，+2372/−373）。
- 全量 gate（HEAD `a6b2e9e`，00:31–00:38）：`_analysis/m108_gate_v35_b.txt`：**646 passed, 0 skipped, 1 warning in 416.35s**；pytest 417.0s；verify_all 26.3s；verify_lv 13.7s；consistency 0.8s；四项 457.9s；AV 噪声 149；wrapper exit 0。
- 辅助：verify_evening exit 0（全部通过）；selfcheck exit 0（全部通过）；demo --fast exit 0；无字体 **166 passed, 5 skipped in 8.59s** exit 0（`m108_nofont.txt`）。
- 隐藏 Tk smoke：`_analysis/refs/v35_menu_click_smoke.py` 通过，日志 `_analysis/m108_v35_click_smoke.txt`。
- 文档门禁：consistency 全部一致；doc audit 未解释 0（实跑见收口 v35.0 §5）。
- clean-clone / 独立复核：待追加（收口 v35.0 §5 后续节）。

## 8. 最终收据（reviewer 修复后）

- 修复后实现+文档提交：**`c639601`**（v35.0 Phase B 复核修复；最终收据由其后 docs-only 提交追加）。
- 最终全量 gate（HEAD `c639601`，2026-12-20 01:04:02 本机）：`_analysis/m108_gate_final.txt`：**648 passed, 0 skipped, 1 warning in 385.76s**（pytest 386.5s；verify_all 20.6s；verify_lv 11.2s；consistency 0.8s；四项 **419.0s**；AV 噪声 149 行；wrapper exit 0）。
- 最终辅助验证（HEAD `c639601`）：verify_evening exit 0（全部通过，`m108_verify_final.txt`）；selfcheck exit 0（全部通过，`m108_selfcheck_final.txt`）；demo --fast exit 0（`m108_demo_final.txt`）；无字体 **168 passed, 5 skipped in 8.14s** exit 0（`m108_nofont_final.txt`，20 UI/session 文件）。
- 最终 clean-clone（HEAD `c639601`）：`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v35_final.zip` **10,175,027 B**；解包到 `F:\gfx100s-emulator\_audit_cleanclone_v35_final` + 2 资产（p0_image.bin、boot.k3s）；**tracked 4045 / initial 4047 = tracked+2**；collect **648 tests（1.82s；exit0 2.2s）**；selfcheck OK（3.0s）；focused **156 passed（9.0s）**；fast gate 32.9s（verify_all 21.2 / verify_lv 10.8 / consistency 0.7；exit0）；demo --fast 11.7s exit0；日志 `_analysis/m108_clean_clone_final.txt`（01:24:19–01:25:18 本机）。
- reviewer-v35-b addendum（`_analysis/m108_review_v35_b.md` §7）：**0 Blocker / 0 新 Major；上轮 2 Major 全部闭环；5 Minor 中 M1–M4 已修、M5 已写文档；3 Nit 已处理；未发现修复引入的新功能问题。** 唯一新增 Nit N4（时点）：README 写「648 项全绿」时最终 gate 尚待跑；本 §8 已实跑 648 passed 并回填（闭环）。
- 文档门禁（最终实跑）：consistency 全部一致；doc audit 命中 166、已解释 166、未解释 0。
