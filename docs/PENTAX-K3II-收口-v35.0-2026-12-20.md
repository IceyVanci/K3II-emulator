# PENTAX K-3 II 固件模拟器 · 收口 v35.0（2026-12-20 · Phase B / Menu P2 首轮）

> 本文件随 v35.0 长程目标逐阶段追加；当前只含 **Phase B 第 1 轮（宿主演示菜单 P2）**。后续 Phase C/A/D 的收口节由推进记录追加。
> 基线：`ce25737`（v34.2 收口）/ 634 tests；本轮 **646 tests**（+12）；代码/测试/文档提交与 gate 收据见 §5（待跑后填）。

## 1. 本轮交付

| 项 | 内容 | 证据 |
|---|---|---|
| 手册数据 | 5 类 14 页签 / **91 顶层行 + 60 组内行**；PDF 渲染页核对的层级/默认值；文本层陷阱单列 | `_analysis/m106_manual_menu_p2_extract.md`、`_analysis/m108_v35_menu_p2.md` |
| 状态模型 | `k3ii/ui/hostmenu.py`：`CATEGORIES`/`MENU_TABS`/`MENU_TAB_ORDER`；`HostMenuModel(tab=...)`、`switch_tab()`、只读 `DETAIL_LAYER`、`detail_children/values`、`tab_values`；Image Capture 子菜单 3 HostParams 保留 | 源码 + `tests/test_ui_hostmenu.py` |
| 渲染 | `k3ii/ui/realscreen.py::render_menu`：类别高亮/页签数/标题序号/7 行窗口/只读 detail 子页（E-Dial 13 行 7 行窗口）/可调子菜单；footer/legend 写 P2 边界 | `tests/test_ui_realscreen_menu.py`、PIL 视觉接触表 |
| 状态机 | `RealStatusSource`：根页 4WL/4WR 切 14 页签、4WOK 进子菜单/只读 detail/提示；**Playback 内 MENU→B1**；退出恢复原页/变体/movie caption/Playback 内部状态；help/info/caption/SOURCES | `test_ui_realscreen_menu.py`、`test_ui_realscreen.py`、hidden Tk smoke |
| CLI/文档 | `run_ui.py` docstring/`--help`/运行模式串；README 顶部+菜单节；入口/收口/推进/验收 | 本文档集 |
| 测试 | +12：`test_ui_hostmenu.py` 5→? / `test_ui_realscreen_menu.py` 6→?（以收集为准）+ BFS caption 测试扩展为 13 来源等价类 + Playback 恢复；collect **646** / 源 def **632**；19 UI focused **154 passed** | `pytest` 输出 |

## 2. 手册数据核对（m106）与纠错

- 手册菜单表位于 PDF p.22–28 / 印刷 p.20–26。`k-3-2.txt`（PDF 文本层）有字体错映射/列乱序：如 Exposure Mode 默认印刷 P 而 txt 为 G；U1/U2/U3 被读作 O/P/Q；E-Dial 的 Tv/Av/P LINE 被读作 I/J/GLINE；Custom Setting 页签文本 E1–E4 而渲染字形似 C1–C4。**以 PDF 渲染页（PyMuPDF 2× 图）为准**，txt 仅做行号索引。
- 初版按 txt 行顺序误把 A3 `Composition Adjust.` 当顶层、A4 `Rotation Direction` 当顶层、D1 漏 `LCD Display`/`LCD Display Settings`、A1 漏 `HDR Capture` 组；m106 对照渲染页后已全部纠正并加测试：
  - A3 顶层 6（Live View 组 6 含 Composition Adjust.；Electronic Level 2；Horizon Correction；AA Filter Simulator；Shake Reduction；Input Focal Length）。
  - A4 顶层 6（Instant Review 6；Digital Preview 4；**E-Dial Programming 13 = 12 曝光模式行 + Rotation Direction**；Button Customization 3；Memory；Save USER Mode）。E-Dial 12 行默认三元组：P `Tv, Av, ->P`；Sv `-, ISO, -`；Tv `Tv, -, -`；Av `-, Av, -`；TAv/M `Tv, Av, P LINE`；B/X `-, Av, -`；4 个 `[movie-camera icon]` 行 P `-, -, -` / Av `-, Av, P LINE` / TAv/M `Tv, Av, P LINE`；Rotation Direction `Rotate Right`。
  - D1 顶层 7（Language/W；Date Adjustment；World Time；Text Size；Sound Effects；LCD Display 组 3 = Guide Display On / Auto Screen Rotation On / Display Color 1；LCD Display Settings 0）。
  - A1 HDR Capture 组 3（HDR Capture Off；Exposure Bracket Value +/-2EV；Auto Align On）；Image Capture Settings 组 4（手册默认 File Format JPEG / JPEG Recorded Pixels `[boxed L]` / JPEG Quality `[3 filled stars]` / RAW File Format PEF；宿主前三项显示 HostParams 当前值）。
  - 类别合计：Rec 26 顶层/51 子项；Playback 6/4；Movie 7/0；Set-up 25/5；Custom 27/0；总 91/60。
- **口径保留**：A1 值表沿用 P1 宿主示例（`Memory Card Options 1`、`AF Assist Light ON`、`Digital Filter OFF`、`HDR Capture OFF/HDR AUTO`、`Pixel Shift OFF`、`Capture RAW 24M`）；`Exposure Mode` 改显示手册默认 `P`；C1 `Movie Capture Settings` 显示 `[FullHD]/30p`；长句/纯动作默认 `-`；Language/W 为 ASCII 占位；E1–E4 保留项目命名并记录异常。

## 3. 测试与验证（当前）

- collect **646**（+12）；源 `def test_` **632**；19 UI focused 文件 **154 passed**；`test_ui_hostmenu.py` + `test_ui_realscreen_menu.py` 共 **23 passed**。
- 回归网：`test_playback_caption_matches_state_for_all_reachable_states` 改造为：非菜单态完整 BFS（跳过 MENU 的内部状态乘积）+ 13 类来源（status/panel A·LV·C/select/liveview/pb_std/pb_select/pb_detail still·movie/pb_hist/pb_hist_rgb/pb_none）逐一验证 MENU 入口（A1/B1）与退出恢复。避免 P2 menu(14 tabs×rows) × 来源态大乘积导致测试超时。
- 隐藏 Tk smoke：`_analysis/refs/v35_menu_click_smoke.py` 通过；日志 `_analysis/m108_v35_click_smoke.txt`。
- 视觉：8 张单图 + 接触表归档 `docs/images/k3ii-v35-menu-*.png`（480×320 宿主 PIL 渲染；图内文字为画面内建标注）；接触表见入口文档 §2。
- 全量 gate（HEAD `a6b2e9e`）：**646 passed, 0 skipped, 1 warning in 416.35s**（四项 457.9s；AV 149；exit 0；`_analysis/m108_gate_v35_b.txt`）。clean-clone：待跑（见 §5）。

## 4. 诚实边界 / 已知未做（Phase B 范围）

- 仍是宿主演示菜单：非固件像素、非真机菜单树、非实时相机设置；仅 Image Capture Settings 的 3 项改 HostParams（RAW PEF 示例），其余只读。
- 图标型/长句默认值、`Language/W`、E-Dial 电影图标行、Custom Setting E1–E4 字形异常均如上明示；不声称全表逐字复刻。
- 未做：真实输入点击（仅隐藏 Tk 回调 + 后续 Phase C 真输入 smoke）；屏幕本身不可点；无发布/打包；固件自然链路未动（Phase A 仅只读侦察，见 `m107_phase_a_scout.md`）。
- 旧 `--camera/--fwmenu` 固件字库菜单路径与 `k3ii/ui/fwmenu.py` 未改。

## 5. 验证收据

- 实现/文档提交：`a6b2e9e`（v35.0 Phase B P2；14 files changed, +2372/−373；含 m106/m107/m108 与四份 v35 文档初稿）。
- 全量 gate：`_analysis/m108_gate_v35_b.txt`（2026-12-20 00:31–00:38 本机）：pytest 417.0s → **646 passed, 1 warning in 416.35s**；verify_all 26.3s（严格基线通过）；verify_lv 13.7s；consistency 0.8s；四项全部通过 457.9s；AV 噪声 149 行；wrapper exit 0（00:38:46）。
- verify_evening/selfcheck/demo：全部 exit 0（`_analysis/m108_verify_evening.txt` 结论全部通过；`m108_selfcheck.txt` 自检结果全部通过；`m108_demo_fast.txt` exit 0）；均 00:41:39 前后完成。
- 无字体：166 passed, 5 skipped in 8.59s，exit 0（`_analysis/m108_nofont.txt`；WINDIR 指向不存在字体目录，20 个 UI/session 文件）。
- 文档门禁：consistency 全部一致（入口 646 / README 646 / 源 def 632 / collect 646）；doc audit 命中 166、已解释 166、未解释 0（注意：m108/m106 新增文本会+命中；收口复核时以实际输出为准）。
- 图片：`docs/images/k3ii-v35-menu-*.png`（8 单图 + 接触表；其中 `k3ii-v35-menu-contact-sheet.png` sha256 前缀 `1cfb91ff8d23`）。
- clean-clone（HEAD TBD）：待跑。
- reviewer-v30 / reviewer-v35-b 独立复核：待收。

## 6. 下一阶段

- 按计划继续 Phase C（响应式/真实输入 smoke/便携打包评估/长稳）；Phase A 侦察已完成（`m107_phase_a_scout.md`），可在 C 后进入只读实验时间盒；Phase D 按需。以本文件后续追加节为准。
