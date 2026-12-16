# m55 独立审查：v18.0 交付（m48–m55）报告/文档 vs 代码/实测

- 审查员：diff-reviewer（独立只读）；2026-12-17 03:30–03:47 本机；仓库 `F:\gfx100s-emulator\pentax`；HEAD `56658f4`（工作树仅多未跟踪 `_analysis/soak/e60/`，非我产物；我唯一写入本文件）。
- 未改源码/测试/文档；未跑全量 pytest / check_all（root 在跑）。小检查：`pytest --collect-only -q -o addopts= -p no:cacheprovider`（0.18 s，**518 collected**）；聚焦 `test_ui_realscreen + keylabels + matrix -k not real_firmware` → 23 passed + 4 个 `tmp_path` PermissionError（m48_gate_env §1 已知裸沙箱环境问题，非逻辑失败）；单跑 `test_inputbridge_tap_matrix_uses_real_firmware_sample` → **1 passed（1.48 s，含 LIVE）**。
- **结论**：无功能性 bug；**3 处必须修**（STATUS_LIST_ONLY 口径与画面/手册编号不符；m51 成功/点击计数错；入口文档过期），另若干建议修。核心交付（518、golden、sha、占位/非 K 键、仅显示、首击失败如实记）基本成立。

## 0. 逐条 verdict

| # | 重点 | verdict | 一句话 |
|---|---|---|---|
| 1 | STATUS_LIST_ONLY 5 / 26 / 21 / 星标 | **问题（必须修 M1）** | 5 项与 STATUS_ITEMS 逐字一致、5+21 账面自洽；但手册 p.12 编号图把 #2 标在星标、#26 标在右下卡图标+2000，这两处 render_status 都已画却称「只列名未画」/归到 #18；真正无图元是 #3/#21/#24；21 项中 #11 仅一个裸 ± 最弱 |
| 2 | 26/28/4+2 常量 vs verifier | **OK** | 代码/tests golden 与报告程序化逐项相等；ASCII/U+002D；页码 4/4 与手册 txt 行号复核一致；panel 无截短 |
| 3 | 测试数 518 / 作者数 504 | **OK（附小项）** | collected=518；`def test_`=504（57 文件）+14 参数化（test_keypad 35→48、test_keypad_matrix 6→7）=518；入口 §8 仍写 516（M3）；弱断言见建议 |
| 4 | 页码映射 / 旧口径残留 | **映射 OK / 残留问题** | caption/source/画面注/README/run_ui 全部 印刷+2=PDF；残留：入口 :5/:92、m44 §4.1、run_ui selfcheck 标签、m53 标题裸 p.10、README 标题 m45→m53、顶部缺 m55 |
| 5 | 诚实边界 / m51 首击失败 | **边界 OK / 计数问题（M2）** | 占位非取景、LIVE 非真机 K、selection 仅显示、DISP↔INFO 未证、0x91/0x21 未定名、实点只证 UI 事件均一致；首击失败如实记且有帧 sha 佐证；但「后 5 次成功」实为 4 次、camera「14 次」实为 15 次 |
| 6 | 范围/一致性 | **多数 OK / 若干未同步** | sha 全部复算命中；历史 sha 与 m51–m53 报告一致；docs/images 与当前渲染逐字节相同；m45/m44 更正块只追加未改旧文；入口 §8/README 顶部/m44 §4.1/m52 措辞过期 |
| 7 | bug / 风险 / 遗留 | **无功能 bug；低风险** | LIVE 进 MATRIX_KEYS 不影响 --camera；PAGE_ORDER 不含 liveview 安全；wrap_label 实际字体安全（max 81px<101px）但字体回退会溢出/重叠；小瑕疵若干 |

## 1. STATUS_LIST_ONLY 5 项 vs 26 项（问题，必须修）

**已核 OK**：`STATUS_LIST_ONLY` 5 项 == `STATUS_ITEMS` 的 #2/#3/#21/#24/#26（`k3ii/ui/realscreen.py:127-133` vs `:88-97`）；`Operation guide, and number of shots during Multi-exposure, Interval Shooting or Interval Composite` 为全文，与 `STATUS_ITEMS[25]`、verifier golden 逐字相等；5 项唯一、真子集、21=drawn（`tests/test_ui_realscreen.py:237-248` 只断言这些恒等式）。

**问题（与手册 p.12 编号图+render 不符）**：
- 手册 `_analysis/refs/pages/p12_hi.png` 及其编号示意（`m53_annot_right.png`）：顶栏 1,2,3 在左（P/USER…、**星标**、叠帧图标），4,5,6,7 在右（Wi-Fi、GPS/LOG、SR ON、电池）；右簇 21 上/22 左/23 中/24 右/25 下；底部 18 在 `12345` 值上、**26 在右下卡图标+2000**。即 #2=星标、#3=叠帧、#21=SPOT 上方图标、#24=右簇图标、#26=右下图标+2000。
- render 实际已画：星标 `realscreen.py:198 _sparkle(d,86,18,7)`；右下圆角卡图标+`2000` `:259-261`（注释自称「卡/存储图标 + 2000」）。`m53_annot_top.png` 也显示顶栏星标与叠帧图标并存。
- 但 `realscreen.py:15-17,123-133`、`m53_status_polish.md:8,22,26,33,52`、`README.md:316`、`PENTAX-K3II-自主推进-2026-12-17.md:61` 写「AE Lock 无可辨识图元」「星标归属无法从页图确认」「5 项只列名未画」「Operation guide 无对应图元」。
- 因此：(1) **「只有这 5 项没有近似呈现」字面不成立**：按手册编号 #2 星标、#26 右下图标+2000 均已画（星标被保守漏计；右下被错记到 #18——#18 按编号是 12345 两个值，也已画）；真正完全无对应图元的是 **#3、#21（本实现只有空矩形 344..376,168..178，不可辨）、#24** → 按编号至少 23/26 有呈现。(2) 规则「顶部星标归属不明不计入」账面自洽（不计→AE Lock 进 list-only），但**事实前提与手册编号图矛盾，且未对同样有归属疑问的右下 2000 一致适用**（它算进 #18）。(3) `test_status_drawn_field_coverage_is_honest` 只测常量账本，不查 render，画面删 10 个图元也绿。
- 修法：(a) 按编号 `STATUS_LIST_ONLY=(#3,#21,#24)`，drawn=23，改 test 的 5/21 断言与三处文档；或 (b) 保留 5 项但改措辞「#2 星标、#26 右下 2000 画面已画；本实现保守不认领/按容量示意计（手册编号图把它们标 #2/#26）」，删「归属无法确认」「只列名未画」，test 改真实断言。

**其余 21 项可辨性（目视 `docs/images/k3ii-realscreen-status.png`，sha cb26651370cb）**：#1 P、#4 wifi 弧、#5 GPS/LOG、#6 SR ON（仅文字）、#7 电池、#9 1/4000、#10 F 5.6、#12 EV 条+标签（-5 4 3 2 1 ▲ 1 2 3 4 +5，无 0）、#13 12800、#14 SPOT、#15 AF.S、#16 ▶1/▶2、#17 RAW/JPEG、#18 12345×2、#19 圆角框 ± 与 +1.0、#20 WB G1 A1、#22 AWB、#23 AF 框、#25 闪电 → 清晰/可辨（#14 与 #23 位置相对手册编号区对调但文字/框可辨；#20 写 WB G1 A1 非 WB 徽标+G1A1，m47 已提）。**偏弱**：#11 EV Compensation/Exposure Bracketing 仅 EV 条左上角一个 12px `±`（`:214`），无值（+1.0 归 #19）；#8 e-dial 弧只画 3 处（快门/光圈/ISO，`:207,210,229`），手册 EV 框左侧第 4 个弧未补。→ 「21 项都有某种图形/文字」基本成立；但 #11 很薄，README「±+1.0」易误读 EV 补偿有值。

## 2. 原文常量 vs table-verifier（OK）

- 程序化解析 `_analysis/m48_manual_tables_verify.md` code block 比对：PANEL 28==28 **True**；STATUS 26==26 **True**；LIVEVIEW 26==26 **True**；INFO_SELECT 4+2 与报告一致；tests `MANUAL_STATUS_26`/`MANUAL_PANEL_28`/`LIVEVIEW_26_GOLDEN` 与报告 golden 全等。无非 ASCII；PANEL/STATUS 连字符均 U+002D。
- 手册 txt 抽核：`k-3-2.txt` 563-576、619-630、804-820、838-843、971-993、1002-1046 与 golden 对应（#3 573-575、#26 621-625、#4 817-819、#20 973-976、#17 840-842、4+2 1005-1045）；页标记 497/500→10、680/682→11、791/794→12、995/997→13 → **PDF=印刷+2，4/4**。
- 无截短：`render_panel`（`:289-310`）用 `wrap_label(name,23)`，无 `name[:19]`/`--`；实测 3 行=#4/#20，2 行=#14/#17/#21，其余 1 行，去空格拼接与原文全等。四屏合图目视 28 项完整；select/liveview 标签无截断。

## 3. 测试数 / 作者数 504（OK 附小项）

- `--collect-only` → **518 collected in 0.18s**。`tests/test_*.py` 的 `def test_` 共 **504**（57 文件）；差 14 = 参数化：`test_keypad.py` 35→48、`test_keypad_matrix.py` 6→7 → 504+14=518。故「作者数 504」对（手写用例函数数），与「518 项」不矛盾。
- 文档同步：README `:8,:107`、入口 `:15,:107` 均 518；m48–m53 报告 510→512→513→516→517→518 与各提交 `test_ui_realscreen.py` def 数（m47 5→m48 7→m49 8→m50 11→m51 11→m52 12→m53 13）逐一相符；m50 matrix 含 LIVE、samples 18（`tests/test_ui_matrix_keys.py:140-160`）与代码一致。**过期**：入口 `:150` 仍写 516（M3）。
- 无明显凑数；弱断言：`test_status_drawn_field_coverage_is_honest`（只测常量）、`test_wrap_label...`（只测纯函数/字符数，不测 render_panel 是否调用、不测像素宽）、`test_run_ui_wires...`/`test_realscreen_does_not_touch_machine`（静态子串/切片易碎）、`test_captions...` 未断言 `SOURCES["panel"]`、`test_info_select...` golden 与代码同源且 `getbbox() is not None` 近乎恒真。

## 4. 页码/口径（映射 OK；残留问题）

- 一致：`realscreen.py:4-8`；`CAPTION` 印10/PDF12、`CAPTION_PANEL` 印12/PDF14、`CAPTION_SELECT` 印13/PDF15、`CAPTION_LIVEVIEW` 印11/PDF13；`SOURCES` 四页同；画面注 `manual print p.12 / PDF p.14`（:295）、`p.13 (PDF p.15)`（:347）、`p.11 (PDF p.13)`（:427）；`run_ui.py:103-106,194-195`；README 表 `:316-319`（印10/12/13/11 ↔ PDF12/14/15/13）；m48/m49/m50 报告；verifier `:23-30`。
- 残留（建议修）：入口 `:5`「v18.0 已落盘，未执行；T0 待用户」与同文件 `:18-24`/README `:9`「执行中 T0 02:49:57」矛盾（M3）；入口 `:92`「按手册版式复刻（m45）」旧说法无页码；`:71` m45 行为历史行；`m44_keys_real_display.md:88-97` §4.1 未更新：selection 行写「状态屏上按 INFO 循环 / 状态屏·控制面板·直方图切换 / PDF p12」，手册实为印刷 p.13（PDF p.15）、4+2 组、按 G 且 control panel 显示时进入；Control Panel 名单也是 m47 定性的旧错表；m44 §6（:130-134）只覆盖 §1/§2/§5 未提 §4.1；`run_ui.py:54` selfcheck 用例名「真机状态屏（手册版式复刻）」（无页码，且与 m48 后「近似版式/索引格」不符；`:37`「三种屏幕源」实为 4；`realscreen.py:510` `_demo`「三页」实为 4；`:433` class docstring「三屏」）；m53 标题/§0 用裸「手册 p.10 图」（`:3` 有双标），宜写印刷 p.10（PDF p.12）。

## 5. 诚实边界 / m51（边界 OK；计数问题）

- Live View 占位非取景：`realscreen.py:352-368` 渐变+斜带+「LIVE VIEW / placeholder (host drawn · no camera image)」；`CAPTION_LIVEVIEW:83-86`；README `:319`；m50 §5 ✓。LIVE 非真机 K：`keypad.py:121-136`、`keylabels.py:36-38`、README `:319`、m50 §1/§5、入口 `:20,:147`、进度 `:35,:45` 均写推断/非 K ✓。selection 仅显示不做 C/D/E：`realscreen.py:313-349` 注 `display only (C/D/E not implemented)`，`handle_key:491-506` 只认 LIVE/KEY8F，四向/4WOK/MENU False，test `:74-76` 钉住 ✓。DISP↔INFO 未证：docstring `:23-27,:487-489`、README `:308`、m49 `:52`、入口 `:148` ✓。0x91/0x21 未定名：`keylabels.py:22,31-33`、test 断言 KEY91 不进 MATRIX_LABELS、m44/m47/入口 §8-5 ✓；未把 LIVE 名安到 KEY91 ✓。
- 实点仅 UI 事件：m51 `:5,:69-70`、README `:322` ✓。m51 §1 的 15 个 camera 帧 hash 全部与表一致（351c/b1a1/85a4/ba40/3043 等逐个 sha256[:12] 复算）；§2 的 19ac/fba7/9117/09a3 一致；03:19:00 状态栏消息格式与 `app.py:570-572` 逐字吻合（该 CUA 截图未存盘，仅代码佐证）。
- **首击失败如实记录 ✓**：m51 `:52,:62` 写 03:18:19 未生效、guard 通过、frame 未变、原因未确认、不计成功也不当键失效；证据帧 `_analysis/refs/m51_rs/04_LIVE.png` sha256[:12]=`91178efa570e`=当时 status 渲染（17937 B，未变），对比成功 `05_LIVE.png`=`09a3a2392a17`（liveview）→ 失败为真 ✓。
- **问题 M2（各错 1）**：(1) 表 `:52-56` LIVE 行 = 1 失败 + **4 成功**（03:18:21 进、03:18:53 出、03:18:55 进、03:18:58 出）；存盘帧 10 个 = 5 DISP + 1 失败 LIVE（`m51_rs/04_LIVE`）+ 4 成功 LIVE（`m51_rs/05_LIVE`、`m51_rs_b/01_LIVE`=退出后 status、`m51_rs_b/02_LIVE`=进 liveview、`m51_rs_b/03_LIVE`=退出后 status）。但 `:62` 写「随后 5 次 LIVE 点击均按预期切换」、`:69`「5 次成功覆盖进出」；README 顶部 `:10`「后 5 次成功」、入口 `:145`「后 5 次成功」、进度 `:46`「后 5 次成功覆盖进出」→ 应为 **4 次成功**（共 5 次 LIVE 点击=1 失败+4 成功）。G5 结论仍成立（进出各 2 次成功），但成功次数夸大 1。(2) camera `:39`「所有 14 次点击 guard=OK」；表 `:22-36` 实为 **15 行**（10 个遗留键中 MENU 点 2 次 + 4WD×4 = 15），`m51_cam*` 存盘 15 帧（含 `m51_cam_d/06_KEY90.png`）→ 应为 15 次（少记 1，非夸大）。

## 6. 范围/一致性（多数 OK；见清单）

- 当前渲染 sha/字节：status `cb26651370cb`/18338、panel `1b3f115698f8`/21924、select `88d332755a23`/17471、liveview `09a3a2392a17`/16542；`docs/images/k3ii-realscreen-{status,panel,select,liveview}.png` 与当前渲染**逐字节相同**，大小合 m54 `:9-12`；`four.png` 984×740、`window.png` 798×540 合 m54 `:13`/m55 `:4`。
- `git show <commit>:k3ii/ui/realscreen.py` 内存 exec 复算：m48/m49 `91178efa570e`+`19ac27d0f0ae`；m50/m51 加 `09a3a2392a17`；m51 `render_info_select=fba7143d9781`；m52 panel `1b3f115698f8` 其余三页不变；m53 status `cb26651370cb`、select `88d332755a23`、panel/liveview 不变 → m51 表、m52 `:18`、m53 `:45`、m51 §4 `:75-76` 全命中 ✓。
- m48_gate_env 日志：`m48_gate_full_0249.txt` 尾部「509 passed, 1 skipped, 1 warning in 378.69s」「四项检查：全部通过，总耗时 418.5 秒」；`m48_verify_evening_0257.txt` 27 行、[OK]×16、[FAIL]×0、9 段、全部通过 → 数字属实。`sandbox_gate.py` 当前 raw docstring 无 SyntaxWarning（02:49 日志警告是入库前版本，a060a00 已修）。m49 报告 `:32,:44` 所列 `_analysis/refs/m49_{select,panel,status}_preview.png` 已不存在（refs 忽略）→ 仅该旧预览无法复核；m50–m53 所列预览/帧/日志均在且大小/hash 对得上。
- m45/m44 更正块**未改旧原文**：`git diff --stat e96da66 HEAD -- _analysis/m45_realscreen_and_clicks.md` = +19 行仅追加（§5/§6）；m44 自 493cb39 仅末尾 +8 行 §6（`:126` 后），无删行。m45 §6 明说旧图为历史 ✓；m44 §6 未覆盖 §4.1（建议修 S2）。
- README §0.5.2 与代码：四页页码/进入/内容、键条顺序 AF / S1 半按 / S2 全按 / DISP / MENU / KEY91 + 第二行 LIVE（`keylabels.py:16,25-26,38`、m55 图）、DISP 三态、LIVE 进出回原页、liveview 页 DISP 不动作（`handle_key:491-506`+tests）均相符；仅 Status 行「21/26…另 5 项只列名」为 §1 问题。
- 未同步/过期：入口 `:5`、`:92`、`:150`；README 顶部 `:10` 缺 m55（入口 `:24` 有）、m52 处「`--fast` 待复测」（m52 提交 `08c2f91`、m53 `4ca9f3c` 均写 `--fast` 四绿；m52 报告 `:31` 只写「见提交前复测」）、README §0.5.2 标题 `:304`「m45 → m53」而正文含 m54/m55 图；`:8`「全量 510 已绿（m53 后 518 全量待收尾）」为诚实现状，root 全量 518 过后须同步实测数字。
- 无法核：m54 报告 `consistency 518 一致`/`doc audit 162/162/0` 与 m55 耗时 ~7 s 未复跑（root 门禁为准）；且 `consistency_check.py:62-77` 只查文档**首个** `**N 项**`，抓不到入口 `:150` 的 516 →「consistency 一致」为真但不能证明无旧数字。

## 7. Bug / 风险 / 未记遗留

- **LIVE 进 MATRIX_KEYS 对 --camera/四向采样：OK 无回归**。`FWMENU_KEY_ORDER=KEY_ORDER+NAV_KEY_ORDER` 仍 11 键（`keylabels.py:31,35`），NAV 不含 LIVE；`--camera` 仍 6+5 键；`app._press_key:543-544` 只对按下 `key_order` 内按钮触发，LIVE 在 --camera 无按钮、无键盘绑定（只有 `<Button-1>` 两处）、body 映射不含 LIVE；`KeyPad` 不遍历 MATRIX_KEYS；全 tests 仅 `test_ui_matrix_keys.py` 引用并已按 6 键更新；单跑真实采样测试 1 passed（LIVE (0,7)、samples==18）。风险仅：今后若把 MATRIX_KEYS 当导航键集枚举会带上 LIVE——目前没有，可留。
- **PAGE_ORDER 不含 liveview：非 bug，可留/建议**。它是 DISP 三态顺序（`:446`）；`KEY8F` 分支先判 `self.page != "liveview"`（`:500`）再 `.index()`，安全返回 False；`_render:465-466` 有 liveview；全仓库无外部引用 PAGE_ORDER。我实测 `status→panel→select→LIVE→liveview→(KEY8F/4WOK 均 False)→LIVE→select→LIVE→liveview→LIVE→select` 往返正常、caption 正确。小瑕疵：`:468` 未知页错误只列 PAGE_ORDER（漏 liveview）；`:433` docstring「三屏」、`:510`「三页」；测试只覆盖 status/panel 进 liveview，未覆盖 select→LIVE→select（逻辑通用，已实测 OK）。
- **`_before_live` 边界：OK**。初始 `"status"`（`:456`）；仅 `page != "liveview"` 时记录（`:496`），故不会记成 liveview；返回即原页；连按/从 select 进出实测正确；无公开路径改 page。
- **wrap_label 23 字符/114px 假设：当前字体安全，回退危险**。实测 `_font(7)`=arialbd.ttf 7px：28 项最长行 `Playback Sound Volume` **81.0 px**（次 79/78/77/75），文本起点 x+13、格右缘 x+114 → 可用 101px，余 20px；三行 ink y+8..y+30（行 bbox 高 6px、行距 8px）< 格高 37；2 行 y+12..26、1 行 y+16..22。segoeuib 78px、arial 81px 均安全；DPI 不影响（PIL 像素字体，Tk 1:1）。**回退**：三字体都缺 → `ImageFont.load_default()`（`:146`，忽略 size）：`Playback Sound Volume` 宽 **112px > 101px**（伸入右格约 8px 压编号/边框）、bbox 高 10px > 8px 行距 → 三行重叠 2px；测试只断言 `len(ln)<=23`。建议 test 用 `_font(7).getlength(ln)<=101` 或按实测折行/打包字体；Windows 目标机风险低（建议修 S6）。
- **panel 4×7 目视：OK**。合图/单图无重叠无截断：#4/#20 三行、#14/#17/#21 两行；标题 8..160 与右注 343..470 不碰，首行 y=30 > 标题底 22，末行 307<320。小瑕疵：`Focusing area (AF` / `point)/Focus Peaking` 括号内断开（不丢字，可改按 `/` 优先折）。
- **Live View 小瑕疵（可留）**：右缘竖线 `x=468,y=80..250`（`:391`）与 `+1.7EV`（`:402`，右端≈470、y≈84..100）右端相切/穿最后字形（线先画字后画）；建议 +1.7EV 左移 4–6px 或竖线移至 x=474。`HDR AUTO` 末端≈188 与 wifi 左缘 190 仅 2px，紧未碰；底行无重叠。
- **未跟踪**：`git status --short` 有 `?? _analysis/soak/e60/`（root 新产物/soak，非我创建）；收尾由 root 决定入库/忽略。Status 视觉弱项见 §1（#11 裸 ±、#8 缺 EV 框弧、#14/#23 位置对调）均属近似档已声明，不阻断。

## 8. 清单

### 必须修
1. **M1（口径/文档/test，§1）**：`STATUS_LIST_ONLY`「5 项只列名未画 / AE Lock 无图元 / 星标归属无法确认 / 21 项有呈现」与手册 p.12 编号图+render 不符（#2 星标 `:198` 已画、#26 右下图标+2000 `:259-261` 已画却计 #18；真无图元 #3/#21/#24）。二选一：`STATUS_LIST_ONLY=(#3,#21,#24)`、drawn=23，改 `tests/test_ui_realscreen.py:237-248`、`m53_status_polish.md:8,22,26,33,52`、进度 `:61`、README `:316`、`realscreen.py:15-17,123-133`；或保留 5 项但改措辞「#2 星标/#26 右下 2000 画面已画，本实现保守不认领/按容量示意计（手册编号图把星标标 #2、右下 2000 标 #26）」、删失实理由，test 改画面/口径真断言。
2. **M2（m51 计数，§5）**：「后 5 次成功」→「后 4 次成功（03:18:21 进/53 出/55 进/58 出；共 5 次 LIVE 点击=1 失败+4 成功）」：`m51_click_evidence.md:62,69`、README `:10`、入口 `:145`、进度 `:46`；m51 `:39`「14 次」→15（表 15 行/存盘 15 帧）。G5 结论不变。
3. **M3（入口过期，§4/§6）**：入口 `:5` 改执行中（T0 02:49:57，见进度）；入口 §8 `:144,:147,:150`：516→518、删「可选打磨：Control Panel 长名截短/Status 缺图字段」（m52/m53 已做）、待做=518 全量门禁收尾/新入口收口 v18.0/soak e60；root 全量 518 出来后同步 README `:8`、入口 `:144,:147` 的「待收尾」为实测 passed/skipped/耗时并跑 verify_evening/doc audit/selfcheck/consistency。

### 建议修
- **S1**：README 顶部 `:10` 补 m55；删/改 m52「`--fast` 待复测」；§0.5.2 标题 `:304` m45→m55；m53 标题/§0 裸 p.10 改双标。
- **S2**：`m44_keys_real_display.md` §4.1（`:88-97`）加【已过时/更正】（selection=印刷 p.13/PDF p.15、4+2 组、按 G 在 control panel 显示时进入；Control Panel 28 项以 m47/m48 为准）；入口 `:92` 注明 m48 起改口径，`:71` 注明历史。
- **S3**：`run_ui.py:54` selfcheck 名改「近似版式·手册示例」；`:37`「四种」；`realscreen.py:433`「三屏」/`:510`「三页」同步 4 页；`:468` 错误列出 liveview 或加 `ALL_PAGES`（PAGE_ORDER 保留 DISP 循环语义并注释）。
- **S4**：测试加固：`test_wrap_label...` 加像素宽 ≤101 并断言 render_panel 调用/画面；`test_status_drawn...` 改真实渲染断言（随 M1）；`test_captions...` 补 panel/select/liveview 的 `info["source"]` 双标；补 select→LIVE→select 与连按 LIVE；`test_run_ui_wires...` 可改 import/运行接线。
- **S5**：`m49_info_select_screen.md:32,44` 的 `m49_*_preview.png` 已不存在，注明临时预览已删/当前图见 `docs/images/k3ii-realscreen-select.png`（sha 88d332755a23）。
- **S6**：`wrap_label` 字体回退（默认字体 112px 溢出、行高 10>8 重叠）见 §7；建议像素宽纳入折行/测试。
- **S7（可留）**：liveview `+1.7EV` 与竖线相切；status #11 仅 `±`（README 可写「EV 条+± 标记；+1.0 属 #19」）；#8 EV 框补第 4 弧；#14/#23 位置对调注明近似；panel `(AF`/`point)` 折行优化。
- **S8**：`_analysis/soak/e60/` 未跟踪，root 收尾处置。

### 可留（不阻断交付）
- m45 旧报告保留历史措辞（已有 §5 m46 更正、§6 m54 追记；git diff 证未改旧原文）；m44 §6 只追加（建议补 §4.1）。
- m49 三张 preview 缺失仅 gitignored 临时物，当前 select 图已由 docs/images 覆盖。
- `STATUS_LIST_ONLY`/`STATUS_ITEMS` 数据本身正确（原文一致）；文档叙述与 `test_...honest` 弱属 M1/S4。
- 未跑全量门禁（遵守约束），root 全量 518 结果为准。本次小检查：collect 518；聚焦 23 passed + 4 个 tmp_path 裸沙箱 PermissionError（已知环境问题，非代码失败）；单跑 LIVE 实采样测试 1 passed。

### 无法核
- 全量 518 pytest / check_all 四项 / verify_evening / doc audit / selfcheck / run_demo 最终结果（root 在跑，未复跑）；m54 报告引用的 consistency 518/doc audit 0 同理未独立复跑（consistency_check 只查首个 `**N 项**`，抓不到入口 516）。
- m51 的 03:19:00 CUA 截图（状态栏矩阵键消息）未存盘：仅由 `app.py:570-572` 格式与表/帧间接佐证；m51 每次点击的 guard/fg_after 文本无独立日志（`refs/m51_*_ui_*.log` 只有 run_ui stdout），但 25 个存盘帧的 sha 与报告表状态一致。
- m55 的「耗时 ~7 s」无日志；窗口图 798×540 与内容核对通过。
- m51 首次 LIVE 点击未生效的根因（报告已明说未确认、未夸大；我亦无法复现确定）。
