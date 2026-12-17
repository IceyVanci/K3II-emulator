# v20 A7 m73 只读复核（diff-reviewer） — HEAD 48069b4

> 2026-12-18 05:10–05:22 本机；仓库 `F:\gfx100s-emulator\pentax`；HEAD `48069b4`（parent `7151053`）；工作树仅 root 未跟踪 `_analysis/soak/e65/`；唯一写入本文件；未改 tracked；未跑全量（e65 在跑）。轻量只读：`--collect-only`（0.16 s）、单跑新 test + nofont 变体、像素/ink/文字 bbox/哈希复算。
> 未复核：全量 533 / verify_evening / doc audit / consistency / selfcheck / demo 未重跑（只核 `m73_gate_full_533.txt` 与既有报告）；`tests/test_ui_realscreen.py` 全 28 条未整跑（只单跑新 test 与 nofont 变体）；m54 脚本未重写（只核现有图 sha/尺寸/目视）。

## 0. 结论与清单

**总评**：24/28 字段版式实现本身成立（24 个字段各有对应图元/文字，23–26 未画；#5 唯一高亮；24 条 ink 守卫不是边框假 PASS；哈希/图/数字 533/341.43/372.2/AV148 均一致；m73 报告对读图推断披露到位）。**但发现 1 个必须修的字体 fallback 回归 + 3 个应修（测试强度、模式名、审计残留旧数字）。**

### 阻断 / 必须修
- **M-1（跨环境字体 fallback 回归；design §4.4 明确要求）**：新 `test_panel_a_mode_layout_and_ink_guards`（`tests/test_ui_realscreen.py:358-402`）**没有** fallback `pytest.skip` 保护。实测 `WINDIR=C:\__no_such_windir__` 单跑 → **1 failed**：`AssertionError: (1, 274, 400)`（`assert got >= PANEL_A_INK_FLOORS[i]`）。正常字体 `1 passed in 0.22s`。后果：m70 刚闭合的「无字体不 failed」被 m73 打破；`docs/...审计文档...:16/:151/:218`、`收口-v20:35`、`当前入口-12-18:25` 仍写「无字体 26 passed, 1 skipped」是对 m70 时 27 条测试的时点值，m73 后 28 条在无字体下会是 **26 passed, 1 skipped, 1 failed**（至少 1 failed）。**修**：在 A test 开头做与 `test_wrap_label...` 相同的 `_font` fallback 检查并 `pytest.skip("无 Windows 字体（fallback）；A 模式 24/28 版式未验证")`；文档同步「无字体 26 passed, 2 skipped（wrap + A 版式均未在 fallback 验证）」，R7/§6-9 补 A 版式。

### 应修
- **S-1（新 test 的证据强度低于设计验收；不是报告虚假）**：m71 设计 §4.1#3 要求屏上值 golden（100-3200/JSON…）、§4.1#4 要求 `PANEL_A_FIELD_RECTS` 独立 golden、§4.4 要求 `textlength`/`textbbox` 文字适框断言。实际 `test_panel_a_mode_layout_and_ink_guards` 只断言：ID 集合 24/23–26 分区、rect 在安全框/两两不交（**循环取自实现自身的 dict，无第二份 golden**）、外圈 ink=0、24 个内缩框 ink≥floor、2 个顶边像素、caption；**没有断言任何字段值/文字、没有 rect 坐标 golden、没有字宽/bbox 断言**。风险：把 `JPEG`→`RAW`、`100-3200`→`200-6400`、`AF.S`→`AF.C`，或把 #16/#17 画进对方格（rect 与内容一起挪）仍会绿——设计自己点名的「原型 #16/#17 放错格」风险不会被此 test 抓住。修：按设计加屏幕值/rect 独立 golden 与 textlength/bbox 断言；至少 m73 报告/README/审计 R4 明写「24 ink 守卫 + 几何断言只证区域有内容/不越界，不证值/字段归属/适框」。
- **S-2（模式名错字：6 mode/6 模式/6-mode → A mode）**：手册 txt `_analysis/refs/k-3-2.txt:795` 为 **`A mode`**（`:967` `C mode`）；p14 左上即 A mode。代码/文档多处写成「A 模式（6 模式）/6 mode/6-mode」：`k3ii/ui/realscreen.py:6,22,209,445,464`、`_analysis/m73_control_panel_a.md:4`、`_analysis/m71_control_panel_design.md:1`、`docs/PENTAX-K3II-当前入口-2026-12-18.md:28`。这是把 m47 的 OCR 字误当名称；统一改「A 模式」（m71 设计行可标历史更正）。不影响渲染，属事实性文案。
- **S-3（审计文档另有旧数字，未随 m73 更新）**：`docs/PENTAX-K3II-审计文档-2026-12-17.md:213` R2 仍写「32/32 guard=OK、11 键全覆盖」，与同文 `:34`/`:151` 的 49/49、16/16 矛盾（m68 补测后未同步 R2）；`:212` R1 仍写「下轮续 e63（改后代码）」，而 `:33` 已写 e63 弃用、e64 3/3。属审计文档自相矛盾旧账（非 m73 引入），建议随下一次文档提交改 R2→「两轮 49/49、16/16」、R1 补 e64 3/3 结论。

### 可选（不阻断）
- **N-1（floors 比例文字）**：`m73_control_panel_a.md:19`「floors（约 35–49%）」与实测不符：实测 floor/actual = **31.8%–38.5%**（#1 400/1167=34.3%，#2 400/1259=31.8%，#28 30/78=38.5%，#7 70/183=38.3%）。实际值与 floors 24 项逐项吻合（见 §1）；仅改文字为「约 32–39%」。
- **N-2（README 标题）**：`README.md:308` 仍「### 0.5.2 真机显示（路线 A：`--realscreen`，m45 → m62）」，正文已含 m65–m73；改 `m45 → m73`。表行 `:321` 已正确更新。
- **N-3（披露位置）**：`m73_control_panel_a.md:26` 已诚实写 #28 A 图不可辨、借 C 图箭头作推断占位；#20 3 星=质量推断；#21 手形→SR 文字近似；#3 语义未知。README `:321`/入口 `:28`/收口 `:75`/审计 R4 只说「A 模式近似版式、图标近似」，未复述 #28 推断；可在 README row / 审计 R4 加半句「含推断箭头 #28 等，详见 m73 报告 §3」。

## 1. 证据清单（命令输出）

```text
git show --stat 48069b4: 14 files +452/-65（README、m54 脚本、m71 设计、m73 报告、审计文档、入口/收口/推进/计划、four/panel png、realscreen.py、run_ui.py、tests）
parent 7151053；e65 started_at 2026-12-18T05:10:28+08:00，commit 48069b4 05:10:09；soak git_at_start {head: 48069b4, dirty: false, source_dirty: false}；git status 仅 ?? _analysis/soak/e65/。
pytest --collect-only -q -o addopts= -p no:cacheprovider → 533 tests collected in 0.16s；tests/test_ui_realscreen.py def test_=28；全部 tests def=519（+14 参数化=533）。
m73_gate_full_533.txt（UTF-16, 908B）：pytest 342.0s / “533 passed, 1 warning in 341.43s (0:05:41)” / “pytest AV 噪声…：148 行” / verify_all 19.3 / verify_lv 10.3 / consistency 0.6 / “全部通过，总耗时 372.2 秒”。
render_panel: 480×320 RGB；两次 tobytes 相同；PNG 19956 B sha256[:12]=e0759a4e8bcd；docs/images/k3ii-realscreen-panel.png 逐字节相同；four=85548 B sha 37fd5ab41f03、984×740；status/select/liveview 现算=efca484d9370/18916、714bd8c72b58/17797、c17401466729/16539（与旧值同，m73 只改 panel/four）。
24 项内缩 ink 实测与 m73 报告 line18 完全一致（零 mismatch）；floors 与报告 line19 全等；floor/actual 31.8%–38.5%。
EDGE(92,92,92) 在 insets 仅 1–2 点且都在字形内部坐标（如 #1 (32,16),(125,16)、#2 (143,38)、#27 (41,280),(69,280)）= 文字抗锯齿，不是边框；无整条 EDGE 边框像素落入 inset。
所有非 BG 像素都在 24 个 FIELD_RECTS 并集内（nonBG outside rects=0；ink outside=0）；24 个 rect 两两无正面积交、均在 (10,4,470,304) 内（测试断言）。
顶边中点像素 24 项：仅 #5=(240,240,240) TEXT，其余 23 项=(92,92,92) EDGE；#5 inset 主填充 (40,40,40)（8189 px），#6 等为 (26,26,26)；#17 内框 (8,8,8)。
31 次 _text 调用字符串全部映射到自身 rect 的 bbox 内（out-of-own-rect=0）；字符串清单无 23–26 的 C-only 名称（Exposure Setting / Recording Sound Level / Playback Sound Volume / Framerate）；#5 选中=100-3200+ISO/AUTO，非 #1/#2 文本行。
正常字体：pytest tests/test_ui_realscreen.py::test_panel_a_mode_layout_and_ink_guards → 1 passed in 0.22s。
无字体（$env:WINDIR=C:\__no_such_windir__）同 test → FAILED；AssertionError: (1, 274, 400)（got>=floors）；wrap test 此时为 skip（m70 已验）。
文档 grep：README:5/:38=533、:321 24/28 A 模式（旧 4×7 标历史）；入口:14/:28/:41；收口:75/:89/:90；审计:20/:28/:98/:215/:264/:284 与 533/341.43/372.2/AV148/sha 全部一致；旧「4×7/字段索引格/非手册版面」仅存于 v18/v19/12-16/12-17 历史段落及「旧为历史」标注（如 README:321、审计 R4:215、收口:75）。
```

## 2. 分项 verdict（对照重点 1–5）

1. **24/28 字段名副其实、23–26 未画 — OK**。`PANEL_A_IDS=range(1,23)+(27,28)` 24 项；`PANEL_A_OMITTED_IDS=(23,24,25,26)`；并集=1..28 且不交（test）。render_panel 绘制 24 个格/图元/值（目视 `docs/images/k3ii-realscreen-panel.png` 与 §1 字符串清单）：#1 ISO AUTO Setting、#2 Adjustment Range、#3 ▶+1/2 徽标、#4 12345×2、#5 ISO/AUTO 100-3200（高亮）、#6 AUTO 菱形、#7 AUTO 圆拱、#8 OFF 同心圆、#9 HDR/OFF、#10 OFF 3×3、#11 ISONR/AUTO、#12 NR/AUTO 时钟、#13 OFF 点阵、#14 OFF 方框、#15 ON 四芒星、#16 AF.S、#17 黑底靶框+白方点、#18 →+1/2、#19 JPEG、#20 L+★×3、#21 SR ON、#22 OFF 斜线框、#27 05/05/2015 10:30 AM、#28 →。无 23–26 名称/图元；无旧 Control Panel(host) 标题/1–28 数字。与 m71 设计 §3.3 一致。**边界**：#28 是借 C 图箭头的推断占位（报告已声明）；#20 3 星=质量推断、#21 手形→SR 文字、#3 语义未知、#17 无值（均已声明）。
2. **几何/ink/高亮 — OK（不是边框假 PASS）**。24 rect 在安全框 (10,4,470,304) 内且两两不交（允许共边）；所有非 BG 像素落在 rect 并集内（无越界/泄漏）；外圈 0 ink。ink 用内缩 3px 框：排除 1px EDGE 边框与 #5 的 2px TEXT 边框；#5 高亮底色 (40,40,40)<60 不计 ink；inset 内无边框像素（仅 1–2 个字形抗锯齿 EDGE 点）；因此 24 项 ink 实测=各字段自身内容；若该格内容全删→0<floor 会红（区域级粗证，非语义/逐像素，同 m70 口径）。高亮：全部 24 格顶边中点仅 #5=TEXT(240)、其余=EDGE(92)；#5 内填充 40 vs 其余 26 → 「唯一高亮=#5 值行」成立。
3. **caption/文档旧说法与数字 — 基本一致**。`CAPTION_PANEL` 已改为「控制面板（A 模式）… 印刷 p.12（PDF p.14）A 模式画面近似复刻 … 24/28 字段；23–26 属 C 模式未画 …」；旧测试断言改为「A 模式/近似复刻/24/28/23–26」且否定「字段索引格/非手册版面」；`run_ui.py --realscreen` help、README `:321`、入口 `:28/:41`、收口 `:75/:89`、审计 `:20/:215/:264/:284` 已同步；533/341.43/372.2/AV148/hash `e0759a4e8bcd`/`37fd5ab41f03` 全部与现算/日志一致；旧 4×7 说法只在历史或已标「旧为历史」。**残留**：审计 R2/R1（S-3）、README 标题（N-2）、6 mode（S-2）、无字体数字（M-1）、floors 比例（N-1）。
4. **推断/过度声称 — 仅 S-2 名称与 N-1 比例文字；未见把推断当实测**。报告 §3 明列 #28 借 C 图、#20 星=质量推断、#21 手形→SR 文字、#3 语义未知、坐标 480×320 重排非扫描直译、非像素级；ink/floors 数字实测吻合；hash/日志可复算。报告未声称 golden/值/文字适框已验证，但设计要求的这些验收未实现（S-1）；README/入口/收口仅称近似版式，未重复 #28 推断（N-3）。
5. **新 test 稳定性 — 正常环境 OK，fallback 环境失败（M-1）**。无随机/时间依赖；render 两次 tobytes 相同；正常字体单跑 1 passed（0.22 s）；ink floors 仅 32–38% 实测（约 2.6–3.1 倍余量），抗锯齿差异不易误报；但缺 fallback skip → WINDIR 无效即 fail。另有 S-1 的覆盖强度问题（无值/坐标 golden、无适框断言）。

## 3. 已验证 OK 列表（可直接引用）

- 24/28 A 模式版式：`PANEL_A_IDS/FIELD_RECTS/SELECTED_ID`、render、caption、pass 断言目视+程序化一致；23–26 无绘制；#5 唯一高亮。
- 24 项 ink 实测与报告逐项相同；floors 逐项相同；inset 不含边框/高亮底，不是边框假 PASS；外圈/边界/不交/无越界通过。
- panel `e0759a4e8bcd`/19956 B、four `37fd5ab41f03`/85548 B（984×740）；status/select/liveview 未变；docs 图与现渲染逐字节同；m73_gate_full_533.txt 数字与 533/341.43/372.2/AV148 一致；533 collected、源 def 519。
- 所有活跃文档的 m73 数字/hash 一致，旧 4×7 只作历史；e65 于 commit 后启动（05:10:28 > 05:10:09）、git_at_start `48069b4` dirty=false。
- 单跑 `test_panel_a_mode_layout_and_ink_guards` 正常字体 1 passed（0.22 s）；正常字体与 fallback 行为差异已实测（见 M-1）。

