# PENTAX K-3 II 固件模拟器 · 收口 v35.0（2026-12-20 · Phase B / Menu P2 + Phase C1 + Phase C2）

> 本文件随 v35.0 长程目标逐阶段追加；当前只含 **Phase B 第 1 轮（宿主演示菜单 P2）**。后续 Phase C/A/D 的收口节由推进记录追加。
> 基线：`ce25737`（v34.2 收口）/ 634 tests；本轮 **648 tests**（+14；含 reviewer 修复新增 2）；reviewer-v35-b 0 Blocker / 2 Major / 5 Minor / 3 Nit，修复与复核见 §5；gate/clean-clone 最终收据见 §5（final 待跑回填，初轮已有）。

## 1. 本轮交付

| 项 | 内容 | 证据 |
|---|---|---|
| 手册数据 | 5 类 14 页签 / **91 顶层行 + 60 组内行**；PDF 渲染页核对的层级/默认值；文本层陷阱单列 | `_analysis/m106_manual_menu_p2_extract.md`、`_analysis/m108_v35_menu_p2.md` |
| 状态模型 | `k3ii/ui/hostmenu.py`：`CATEGORIES`/`MENU_TABS`/`MENU_TAB_ORDER`；`HostMenuModel(tab=...)`、`switch_tab()`、只读 `DETAIL_LAYER`、`detail_children/values`、`tab_values`；Image Capture 子菜单 3 HostParams 保留 | 源码 + `tests/test_ui_hostmenu.py` |
| 渲染 | `k3ii/ui/realscreen.py::render_menu` + `_menu_window` 纯函数：类别高亮/页签数/标题序号/7 行窗口/只读 detail 子页（E-Dial 13 行 7 行窗口）/可调子菜单；footer/legend 写 P2 边界；detail submenu 父项拒绝 | `tests/test_ui_realscreen_menu.py`、PIL 视觉接触表、`m108_layout_budget.txt` |
| 状态机 | `RealStatusSource`：根页 4WL/4WR 切 14 页签、4WOK 进子菜单/只读 detail/提示；**Playback 内 MENU→B1**；退出恢复原页/变体（含 panel 宿主改值格后缀）/movie caption/Playback 内部状态；help/legend/info/caption/SOURCES | `test_ui_realscreen_menu.py`、`test_ui_realscreen.py`、本地 hidden/visible Tk smoke |
| CLI/文档 | `run_ui.py` docstring/`--help`/运行模式串；README 顶部+菜单节；入口/收口/推进/验收 | 本文档集 |
| 测试 | +14：`test_ui_hostmenu.py` 5→12 / `test_ui_realscreen_menu.py` 6→13（+ 修复新增 2）+ BFS caption 扩展为 13 来源等价类 + Playback 恢复；collect **648** / 源 def **634**；19 UI focused **156 passed** | `pytest` 输出 |

## 2. 手册数据核对（m106）与纠错

- 手册菜单表位于 PDF p.22–28 / 印刷 p.20–26。`k-3-2.txt`（PDF 文本层）有字体错映射/列乱序：如 Exposure Mode 默认印刷 P 而 txt 为 G；U1/U2/U3 被读作 O/P/Q；E-Dial 的 Tv/Av/P LINE 被读作 I/J/GLINE；Custom Setting 页签文本 E1–E4 而渲染字形似 C1–C4。**以 PDF 渲染页（PyMuPDF 2× 图）为准**，txt 仅做行号索引。
- 初版按 txt 行顺序误把 A3 `Composition Adjust.` 当顶层、A4 `Rotation Direction` 当顶层、D1 漏 `LCD Display`/`LCD Display Settings`、A1 漏 `HDR Capture` 组；m106 对照渲染页后已全部纠正并加测试：
  - A3 顶层 6（Live View 组 6 含 Composition Adjust.；Electronic Level 2；Horizon Correction；AA Filter Simulator；Shake Reduction；Input Focal Length）。
  - A4 顶层 6（Instant Review 6；Digital Preview 4；**E-Dial Programming 13 = 12 曝光模式行 + Rotation Direction**；Button Customization 3；Memory；Save USER Mode）。E-Dial 12 行默认三元组：P `Tv, Av, ->P`；Sv `-, ISO, -`；Tv `Tv, -, -`；Av `-, Av, -`；TAv/M `Tv, Av, P LINE`；B/X `-, Av, -`；4 个 `[movie-camera icon]` 行 P `-, -, -` / Av `-, Av, P LINE` / TAv/M `Tv, Av, P LINE`；Rotation Direction `Rotate Right`。
  - D1 顶层 7（Language/W；Date Adjustment；World Time；Text Size；Sound Effects；LCD Display 组 3 = Guide Display On / Auto Screen Rotation On / Display Color 1；LCD Display Settings 0）。
  - A1 HDR Capture 组 3（HDR Capture Off；Exposure Bracket Value +/-2EV；Auto Align On）；Image Capture Settings 组 4（手册默认 File Format JPEG / JPEG Recorded Pixels `[boxed L]` / JPEG Quality `[3 filled stars]` / RAW File Format PEF；宿主前三项显示 HostParams 当前值）。
  - 类别合计：Rec 26 顶层/51 子项；Playback 6/4；Movie 7/0；Set-up 25/5；Custom 27/0；总 91/60。
- **口径保留**：A1 值表沿用 P1 宿主示例（`Memory Card Options 1`、`AF Assist Light ON`、`Digital Filter OFF`、`HDR Capture OFF/HDR AUTO`、`Pixel Shift OFF`、`Capture RAW 24M`）；`Exposure Mode` 改显示手册默认 `P`；C1 `Movie Capture Settings` 显示 `[FullHD]/30p`；长句/纯动作默认 `-`；Language/W 为 ASCII 占位；E1–E4 保留项目命名并记录异常。
- **根/子值差异（reviewer M5）**：A1 根页 HDR 跟 HostParams（默认 `HDR AUTO`），HDR Capture 只读 detail 显示手册默认 `Off`；detail 是手册值示例、非实时设置，两者不必一致。

## 3. 测试与验证（当前）

- collect **648**（634+14）；源 `def test_` **634**；19 UI focused 文件 **156 passed**；`test_ui_hostmenu.py` + `test_ui_realscreen_menu.py` 共 **25 passed**。
- focused 选择集（19 文件，`-o addopts= -p no:cacheprovider -q`）：`test_ui_hostmenu.py test_ui_realscreen_menu.py test_ui_window_actions.py test_ui_body_view.py test_ui_realscreen.py test_ui_panel_hostsync.py test_ui_hostparams.py test_ui_hostdials.py test_ui_window_layout.py test_ui_panels.py test_ui_keybindings.py test_ui_controls_widgets.py test_ui_controls_panel.py test_ui_matrix_keys.py test_ui_keylabels.py test_ui_ui_theme.py test_ui_ui_theme_app.py test_ui_ui_prefs.py test_ui_ui_prefs_app.py`。
- 回归网：`test_playback_caption_matches_state_for_all_reachable_states` 改造为：非菜单态完整 BFS（跳过 MENU 的内部状态乘积）+ 13 类来源（status/panel A·LV·C/select/liveview/pb_std/pb_select/pb_detail still·movie/pb_hist/pb_hist_rgb/pb_none）逐一验证 MENU 入口（A1/B1）与退出恢复。避免 P2 menu(14 tabs×rows) × 来源态大乘积导致测试超时。
- 隐藏/可见 Tk smoke（本地 ignored，不入 clean clone；断言摘要见 m108 §4）：`v35_menu_click_smoke.py`（`_on_key_click` 直调）与 `v35_menu_event_smoke.py`（可见 Tk `event_generate('<Button-1>')` 绑定路径）均通过；日志 `m108_v35_click_smoke.txt` / `m108_v35_event_smoke.txt`。
- 布局预算：初版 P2 menu root `1240×1310`/caption 1220/help 346 超主窗；缩短 caption/root help、更新 legend 后 hidden Tk 实测 **MAX_REQ=1293 / MAX_REQ_W=1017 / captionW=997 / helpH=329**（`_analysis/m108_layout_budget.txt`）。
- 回归补强（reviewer）：legend P2 专项断言；panel 改值后缀退出即恢复；13 组 60 子项标签+默认值 golden；`_menu_window` 纯函数 + `rows 7-13/13` 提示捕获；`capture` detail 拒绝；`switch_tab` 归零 sub/detail 索引；unused imports 清理。
- 视觉：8 张单图 + 接触表归档 `docs/images/k3ii-v35-menu-*.png`（480×320 宿主 PIL 渲染；图内文字为画面内建标注）；接触表见入口文档 §2。
- 全量 gate 初轮（HEAD `a6b2e9e`）：**646 passed, 0 skipped, 1 warning in 416.35s**（四项 457.9s；AV 149；exit 0；`_analysis/m108_gate_v35_b.txt`）。最终 HEAD 的 gate/clean-clone 见 §5 收据（已实跑）。

## 4. 诚实边界 / 已知未做（Phase B 范围）

- 仍是宿主演示菜单：非固件像素、非真机菜单树、非实时相机设置；仅 Image Capture Settings 的 3 项改 HostParams（RAW PEF 示例），其余只读。
- 图标型/长句默认值、`Language/W`、E-Dial 电影图标行、Custom Setting E1–E4 字形异常均如上明示；不声称全表逐字复刻。
- 未做：真实 OS 输入（仅本地 Tk 直调 + 可见 event_generate 绑定 smoke；Phase C 真输入 smoke）；屏幕本身不可点；无发布/打包；固件自然链路未动（Phase A 仅只读侦察，见 `m107_phase_a_scout.md`）；无 CUA 实拍窗图（图均为宿主 PIL 渲染）。
- 旧 `--camera/--fwmenu` 固件字库菜单路径与 `k3ii/ui/fwmenu.py` 未改。

## 5. 验证收据

- **初轮**（reviewer 修复前）：实现/文档提交 `a6b2e9e`；gate 收据提交 `e16b0b9`；全量 gate HEAD `a6b2e9e` **646 passed, 1 warning in 416.35s**（四项 457.9s、AV149、exit0、`_analysis/m108_gate_v35_b.txt`）；verify_evening/selfcheck/demo exit0；无字体 166 passed,5 skipped；clean-clone HEAD `e16b0b9` 646 collected / selfcheck OK / focused 154 / fast 33.4s / demo 11.9s（zip 10,145,114 B；tracked 4043/initial 4045）——**已被 reviewer 修复后的最终收据取代**，仅作历史。
- reviewer-v35-b：`_analysis/m108_review_v35_b.md`（初轮 0 Blocker / 2 Major / 5 Minor / 3 Nit；核心状态机/数据无功能错误）。**修复后 addendum（§7）**：0 Blocker / 0 新 Major；上轮 2 Major 全部闭环；5 Minor 中 M1–M4 已修、M5 已写文档；3 Nit 已处理；未发现修复引入的新功能问题；唯一新增 Nit N4（README 648 全绿时最终 gate 未跑）已由最终 gate 实跑闭环。
- **最终实现+文档提交**：`c639601`（v35.0 Phase B 复核修复；12 files changed，+439/−63；含 m108_review/m109，收据由后续 docs-only 提交追加）。
- **最终全量 gate**（HEAD `c639601`，2026-12-20 01:04:02 本机）：`_analysis/m108_gate_final.txt`：**648 passed, 0 skipped, 1 warning in 385.76s**（pytest 386.5s；verify_all 20.6s；verify_lv 11.2s；consistency 0.8s；四项 **419.0s**；AV 噪声 149；wrapper exit 0）。
- **最终辅助验证**（HEAD `c639601`）：verify_evening exit 0（全部通过）；selfcheck exit 0（全部通过）；demo --fast exit 0；无字体 **168 passed, 5 skipped in 8.14s** exit 0（`m108_verify_final.txt` / `m108_selfcheck_final.txt` / `m108_demo_final.txt` / `m108_nofont_final.txt`）。
- **最终 clean-clone**（HEAD `c639601`，01:24:19–01:25:18）：`_analysis/refs/clean_clone_v35_final.zip` **10,175,027 B**；解包 `F:\gfx100s-emulator\_audit_cleanclone_v35_final` + 2 资产；**tracked 4045 / initial 4047 = tracked+2**；collect **648（1.82s，exit0 2.2s）**；selfcheck OK（3.0s）；focused **156 passed（9.0s）**；fast gate **32.9s**（verify_all 21.2 / verify_lv 10.8 / consistency 0.7；四项 32.8s；exit0）；demo --fast 11.7s exit0；日志 `_analysis/m108_clean_clone_final.txt`。
- 文档门禁：最终 consistency 全部一致；doc audit 命中 166、已解释 166、未解释 0（实跑 exit0）。
- 图片：`docs/images/k3ii-v35-menu-*.png`（8 单图 + 接触表；其中 `k3ii-v35-menu-contact-sheet.png` sha256 前缀 `1cfb91ff8d23`）。

## 6. 下一阶段

- 按计划继续 Phase C（响应式/真实输入 smoke/便携打包评估/长稳）；Phase A 侦察已完成（`m107_phase_a_scout.md`），可在 C 后进入只读实验时间盒；Phase D 按需。以本文件后续追加节为准。

## 7. Phase C1（视口纯逻辑/工作区诊断基础）

> 2026-12-20 01:29 起；基线 `aab963a`（Phase B 收口）。**C1 不改变真实窗口几何/布局/像素**；只提供可测的视口算法与只读诊断，C2 再接入。

### 7.1 交付

- `k3ii/ui/viewport.py` + `tests/test_ui_viewport.py`（**10 tests**，reviewer 修复后）+ `run_ui.py --ui-info [--sim-workarea WxH]`（不建窗；不导入 TkApp/不启动引擎；`k3ii/ui/__init__.py` 惰性导出使诊断链不加载 unicorn/Tk/PIL/session）；报告 `_analysis/m110_v35_c1_viewport.md`、复核 `_analysis/m110_review_v35_c1.md`。
- 主机实测：screen 2560×1440、work_area 2560×1392、dpi_ratio 1.0、full、fit_main 1034×1293、simulated false。模拟 1366×728：compact、fit_main 1034×672、simulated true。
- 计数（修订后）：collect **658**（648+10）；源 def **644**；20 UI focused（19 + viewport）**166 passed**（以最终实跑为准）。
- reviewer-v35-c1（初轮 0 Blocker / 2 Major / 6 Minor / 5 Nit）：M1 已修（chrome 宽 16 计入 full 边界 **1066×1349**/fit 宽度 992/768 等）；M2 已修（惰性包初始化 + sys.modules/audit hook/无资产隔离测试；`--ui-info` 不加载 unicorn/Tk/PIL/session）；m1 clamp 边界、m2 空 `--sim-workarea=`、m3 文档、m4 严格校验、m5 隔离/运行时测试、m6 DPI 关系式；N1/N2/N4 同步。addendum 闭环（见 §5.2 收据）。
- 诚实边界：C1 是纯逻辑/只读诊断；**C1 没有 `--ui-scale` CLI**（仅 `resolve_ui_scale()` API/诊断字段；C2 才新增 CLI 并应用 Tk scaling/尺寸）；`--sim-workarea` 是显式模拟（simulated:true）；未做真实 DPI 屏验证；未发布、未改固件/镜像/检查点/引擎/旧屏像素；**C1 尚未改变真实窗口几何/布局**。

### 7.2 收据

- 初轮（含待修 M1/M2）：提交 `d8cf23c`；全量 gate HEAD `d8cf23c` 657 passed/427.86s/四项466.5s/AV149/exit0（`_analysis/m110_gate_v35_c1.txt`）；clean-clone（zip 10,194,572B/tracked 4048/initial 4050）与辅助/无字体 177 passed,5 skipped（`m110_*_c1.txt`）——**已被修订后收据取代**。
- **修订后提交**：`b28ad24`（v35.0 Phase C1 复核修复；11 files，+533/−161；含 m110_review）。
- **修订后全量 gate**（HEAD `b28ad24`，2026-12-20 01:55:02）：`_analysis/m110_gate_c1_final.txt`：**658 passed, 0 skipped, 1 warning in 438.28s**（pytest 439.2s；verify_all 23.3s；verify_lv 12.6s；consistency 0.9s；四项 476.0s；AV149；exit0）。
- **修订后辅助/无字体**：verify_evening / selfcheck exit0（全部通过）；demo --fast exit0；无字体 **178 passed, 5 skipped in 9.58s**（`m110_verify_c1_final.txt` / `m110_selfcheck_c1_final.txt` / `m110_demo_c1_final.txt` / `m110_nofont_c1_final.txt`）。
- **修订后 clean-clone**（HEAD `b28ad24`，01:56:02–01:57:18）：`clean_clone_c1_final.zip` **10,215,045 B**；`_audit_cleanclone_c1_final` +2 资产；tracked **4049** / initial **4051**；collect **658（2.40s，exit0 3.0s）**；selfcheck 3.6s；focused 166（12.7s）；fast_gate 41.7s（verify_all 27.1 / verify_lv 13.6 / consistency 0.9；四项 41.6s）；demo 15.0s；全 exit0（`m110_clean_clone_c1_final.txt`）。
- **reviewer-v35-c1 addendum（`m110_review_v35_c1.md` §7）**：M1/M2 闭环；m1–m6 闭环；N1/N2/N4 闭环；**0 新 Blocker/Major，无修复回归**；余 Nit N6（resolve_ui_scale docstring 未写 round）/N7（非 dict Mapping/set 迭代与 parse_sim 下划线数字）在 C2 修；N5 时点项由本节实跑闭环。

## 8. Phase C2（响应式主窗/滚动宿主/`--ui-scale`/安全面板排布；reviewer 复核通过）

> 基线 `6bacc3e`（C1 最终收据）；本阶段只改宿主 Tk 窗口布局/缩放/面板排布，不改固件/镜像/检查点/引擎/示意屏像素；真实 125/150% DPI 显示器未测，`--ui-scale`/`--sim-workarea` 为显式模拟。

### 8.1 交付（含 reviewer-v35-c2 修订）

- `viewport.plan_responsive` + `expand_client_anchor`（客户区→保守外框 16×40）；`panel_layout.py`（pack_region / plan_panel_positions / legacy_positions_valid）；`TkApp` responsive：工作区 fit/定位、compact 纵+横滚动宿主、`--ui-scale` Tk scaling（close 恢复）、`--sim-workarea` 模拟标题/状态；`arrange_panels` 工作区 2D 打包/级联；`open_panel` 保存位置 clamp（均仅响应式生效，旧模式零影响）；C1 N6/N7 修复。
- **reviewer-v35-c2（`m111_review_v35_c2.md`，95cbde6 vs 6bacc3e）**：0 Blocker / 4 Major / 6 Minor / 4 Nit。已修：
  - M1：tile_right/left 用 anchor∩work 可见矩形，返回前逐窗在界/不压窗；anchor 全在 work 外→tile_work/cascade；负 gap/重复 id 拒绝；新增 5 组外置 anchor+偏移 work 测试。
  - M2：隐藏 Tk 改 alpha=0 已映射（非 withdraw）；断言 canvas 实际 1017×655、content 1017×1276/1024×1449/1218×1739、xview .993/.835→1、yview .513→1；菜单打开后 content/region 1017×1293、仍可到底。
  - M3：`arrange_panels` 取 winfo 客户区 anchor(16,39,1034,1293)，扩为 (8,7,1050,1333) 保守外框后校验/排布；报告/测试更正 anchor 口径并 02:27 重测真实 bounds。
  - M4：拨轮画布/值标签/参数值标签 `<MouseWheel>` 绑定返回 `"break"`；root 滚动处理跳过这些 widget；高精度 |delta|<120 仍 ±1 格；单测+静态绑定断言。
  - Minor：旧模式零影响条件化（测试非响应式 (-500,999) 保持）；cascade 文案如实说明超大窗可溢出；legacy 整数/正尺寸/anchor 在界/重复 id；CLI 无效参数运行时审计无 Tk/引擎/资产；恢复 Tk scaling；高精度滚轮。
- 测试：+15（`test_ui_panel_layout.py` 8 + `test_ui_c2_responsive.py` 7）→ collect **673**（658+15）；源 def **659**；22 UI focused **181 passed**；+session **198 passed**。
- 真实窗口（CUA 只读，修订后 02:27）：full+3 面板 bounds 全在 2560×1392 内且无叠：main(15,8,1036×1325)、float(1068,7,515×440)、controls(1586,7,587×658)、body(1068,668,790×312)；compact 125%：bounds(165,8,1036×704) 落在 sim 1366×728，标题「模拟工作区 1366×728」，状态栏「紧凑布局…可滚动…模拟工作区…UI 缩放 1.25x」。截图 `docs/images/k3ii-v35-c2-*.png`。
- 映射隐藏 Tk：full `1034x1293+8+8`；sim1366 root `1034x672+158+8`、canvas 1017×655 mapped、content 1017×1276、yview [0,.5133]→[.4934,1]；sim1024 root 992×712+8+8、canvas 975×695；125% content1024×1449、xview [0,.9932]→[.0068,1]；150% content1218×1739、xview [0,.835]→[.165,1]；full+1.25 content1033×1449、xview [0,.9845]→[.0155,1]；script scaling≈1.6663/1.998。
- 边界：`--sim-workarea`/`--ui-scale` 是显式模拟（标题/状态/JSON）；CUA 滚动/点击因 FOREGROUND_REQUIRED/FOREGROUND_DENIED 未成功（未绕过；滚动由映射隐藏 Tk 断言+可见滚动条证明；真实输入尝试记 m112）；极小屏 tile_work 可覆盖主窗（互不叠）或 cascade 超大窗可贴边溢出；未发布/未碰引擎；C2 时点未做 C3 真实输入/C4（见 §9）。

### 8.2 收据

- 初轮 `95cbde6`（gate 670 passed/435.67s；nofont190+5；clean-clone 全过）为历史，被复核修订后收据取代。
- **修订后提交**：**`94b282e`**（v35.0 Phase C2 复核修复；14 files changed +472/−145）。
- **修订后全量 gate**（HEAD `94b282e`，02:48:25）：`_analysis/m111_gate_v35_c2_final.txt`：**673 passed, 0 skipped, 1 warning in 351.74s**（pytest 352.9s；verify_all 19.1s；verify_lv 10.2s；consistency 1.3s；四项 **383.5s**；AV149；exit0）。
- **修订后辅助/无字体**：verify_evening/selfcheck/demo exit0（全部通过）；无字体 **193 passed, 5 skipped in 16.80s** exit0（`m111_verify_c2_final.txt` / `m111_selfcheck_c2_final.txt` / `m111_demo_c2_final.txt` / `m111_nofont_c2_final.txt`）。
- **修订后 clean-clone**（HEAD `94b282e`，02:49:13–02:50:23）：`clean_clone_c2_fix.zip` **10,520,665 B**；`_audit_cleanclone_c2_fix` +2 资产；tracked **4058** / initial **4060**；collect **673（2.24s，exit0 2.8s）**；selfcheck 3.4s；focused **181（18.4s）**；fast gate **34.1s**（verify_all 20.9 / verify_lv 11.5 / consistency 1.6；四项 34.0s）；demo 11.8s；全 exit0（`m111_clean_clone_c2_fix_final.txt`）。
- **reviewer-v35-c2 addendum**：M1–M4 全部闭环，**0 Blocker / 0 剩余 Major**；840 组纯几何 BAD 0；余 5 条 Nit/Minor 不阻断（pack_region 重复 id 返回 None、真实滚轮 event_generate 未跑（C3 前台限制已声明）、固定 chrome 高 DPI 未验（已声明）、alpha=0 探针 sleep、口径小项）。C1 Nit N6/N7 已修。真实 OS 输入 C3 负结果见 m112，未冒充已验。

## 9. Phase C3 / C4（真实输入负结果 + 便携评估 + UI soak；reviewer 复核通过）

> 基线 `a36dc45`（C2 最终收据）；C3 只做可见探针/只读截图尝试；C4 不改固件/镜像/检查点/引擎/像素，不发布/不上传。

### 9.1 C3 真实输入（负结果）

- CUA 可见探针：后台 `win.click` dispatched 但无 handle_key/画面变化；`app.activate()` **FOREGROUND_DENIED**；按规则未绕过、未用 SendInput 脚本、未重试。真实系统点击/滚轮本会话未验证，未冒充通过；需用户置前台后重跑。报告 `_analysis/m112_c3_real_input.md`，日志 `_analysis/m112_c3_input_probe.log`。

### 9.2 C4 交付与实测

- `tools/build_portable.py` 实际构建离线完整 CPython3.13.12+Tk+unicorn2.1.4+Pillow12.1.1 目录/zip（reviewer 修复后最终）：plan 1,878/130,578,184B；目录 manifest 前 1,881 文件/130,580,267B、含 manifest **1,882 文件/130,605,051B（≈124.55MiB）**；zip **43,038,909B（≈41.05MiB）** SHA-256 `e4f99069f672501b09c4a3873cef3094d1a4a396520fea067e964276f2885765`、**1,882 entries**、无自检/运行产物；`-sE -B` 隔离 user-site/PYTHONPATH（投毒 PYTHONPATH 解包副本实测 info/selfcheck/compact125 全过）；必需镜像 16.8MB 已带、检查点可选已带、无字体、无 PyInstaller（未安装）；`verify_ok=true`（3 条命令）；`PORTABLE_THIRD_PARTY_NOTICES`（unicorn wheel 无独立 license 文本缺口记录）；本地 ignored 产物不提交/不发布；`--replace/--zip` 安全护栏 + 测试。
- `tools/ui_soak.py` 真实四窗 `--auto` soak：30s/90s/300s 全 PASS（6/18/60 采样；4 窗每次；bounds 稳定全在 work；auto 6/6、18/18、60/60；WS 193.1–194.9MiB；Private 165.9–167.6MiB；CPU Δ 1.55/6.41/20.17s；句柄491–494；GDI204–210）。auto 字节不变需按 mtime 统计（首轮 30s hash-only 误报 0 保留历史）；加固 summarize（M2）：空窗采样/中途死/metrics 缺失 fail、auto 阈值 max(2,N−1)；原样本复算全 PASS。soak 不伪造交互（C3 前台拒绝，菜单真实点击未验）。产物共 12 文件入库 `_analysis/soak_v35/`（非 ignored）。
- `tests/test_c4_tooling.py` **5 tests**（soak self-test/dry-run、summarize 失败路径强化、便携 check-only 计划/资产/排除、DETACHED pythonw 真 None guard、build safety replace/zip/缺镜像）→ collect **678**（673+5）；源 def **664**；22 focused 181；+session 198。`run_ui.py` stdout/stderr None guard（真 None 验证，reviewer M1）。截图 `docs/images/k3ii-v35-c4-portable-compact-s125.png`（最终重建后更新）；报告 `_analysis/m113_v35_c4_package_soak.md`、reviewer `_analysis/m113_review_v35_c4.md`。

### 9.3 收据

- 初轮提交：`266df44`（gate 677 passed/364.82s/四项396.3s/AV149/exit0；clean-clone 首轮因测试文件名笔误 focused/no-font 未跑，后修正；历史）。
- **reviewer-v35-c4 初轮**（`m113_review_v35_c4.md`）：**0 Blocker / 3 Major / 9 Minor / 8 Nit**；修订：M1 detached pythonw 真 None sentinel rc0/rc2；M2 window_counts 空窗/中途死/metrics 缺失/auto 阈值；M3 `--replace/--zip` 安全（仅本工具构建目录、拒绝危险路径/任意 zip、先校验后原子替换）；Minor `-sE` 隔离、自检产物清理、notices/许可缺口、`--check-only` 缺资产、加固 summarize、文档口径。
- **reviewer-v35-c4 addendum**：**M1–M3 全部闭环；0 Blocker / 0 剩余 Major**；余非阻断 6 Minor+2 Nit（proc_metrics 返回值、PORTABLE_README 许可措辞、replace 先删旧 out 后验 zip、tmp 名、csv_contract 名/环境断言、zip 非可复现；详见 m113 §6/§7）。
- **修订后提交**：**`70db64a`**（v35.0 Phase C4 复核修复；10 files +294/−71）；测试 collect **678**（673+5）；源 def **664**；22 focused 181；+session 198。
- **修订后全量 gate**（HEAD `70db64a`，03:29:55）：`_analysis/m113_gate_v35_c4_final.txt`：**678 passed, 0 skipped, 1 warning in 361.92s**（pytest 362.6s；verify_all 19.7s；verify_lv 10.4s；consistency 0.8s；四项 393.5s；AV149；exit0）。
- **修订后辅助/无字体**：verify_evening/selfcheck/demo exit0；无字体 **198 passed, 5 skipped in 17.24s** exit0（`m113_*_c4_final.txt` / `m113_nofont_c4_final.txt`）。
- **修订后 clean-clone**（HEAD `70db64a`，03:30:40–03:31:45）：zip **10,640,722 B**；`_audit_cleanclone_c4_final` +2 资产；tracked **4077** / initial **4079**；collect **678（2.17s；exit0 2.6s）**；selfcheck 3.0s；focused（22 UI + C4）**186（18.2s）**；fast gate **30.8s**（verify_all 19.5 / verify_lv 10.5 / consistency 0.8；四项 30.7s）；demo 10.8s；全 exit0（`m113_clean_clone_v35_c4_final.txt`）。
- 边界：C3 真实输入未验；便携未发布/未签名/未在无 Python 干净机或非 Windows 验；未双击 bat 交互；soak 30/90/300s 仅本机 96DPI 单屏 origin 四窗 auto，不外推小时级无泄漏；不改固件/镜像/检查点/引擎/旧屏像素。

## 10. Phase A 只读时间盒（E1/E2/E3 全负；结论与边界）

> 2026-12-20 03:34–03:37；基线 `7df423d`；只读资产（p0_image sha256 `1b87bf35…14cfc`、boot.k3s `9bbf202b…dd42` 前后不变）；新增 `_analysis/phase_a/` 脚本/输出与 `_analysis/m114_phase_a_results.md`；未改固件/镜像/检查点/引擎/产品代码/测试。

- **E1**：P-cold 执行 3,539,094 idle-wfi，2 次非 tick（handle20/22,mask0x80000000）；P-resume +20M/200tick：100 tick(handle128,mask0x02)+5 非 tick（handle60/mask0x80000×2、handle121/mask0x04×2、handle126/mask0x04×1）；全 SVC/LR0x215203C；**target105/106/107 命中 0**，位图0，commit0；仅 tick+固定小集合；负。
- **E2**：C-Core 诊断（非真机，跳过 SCTLR）2M/20块 wall1.91s，SVC{2:1445}，里程碑与 E41 一致；服务/事件/显示/按键 PC 与内存写**全 0**；位图0/0/0；`[0x4041E87C]=0` 记录但无阳性解锁；入库脚本复跑一致；负。
- **E3**：强制 post 105/106/107 成功（位图[4,1,1]/slot state[1,1,1]）；+20M/200tick 仅 DPU 7,088 写（全 offset0x500 触发）+DISPLAY_STATE 7,088 写；**commit0、layer_upload0、UI14=0、draw/present/upload0、descriptor0、handle0xFFFFFFFF**；负；对照 10M 全 0。
- **结论**：m107 §4.2 全负分支成立——零补丁只读约束下 Phase A 不可解锁；两层独立缺失；停止 A 线，不修改产品基线/不声称自然调度/真机菜单；E4 可选静态映射未做。全部产物与复现命令在 m114 / `_analysis/phase_a/`。

## 11. Phase D 工程化 / 发布准备（不发布）

> 2026-12-20 03:40 起；基线 `5ed8bf9`；只做本地工具/版本/文档/只读检查；未发布/未上传/未签名/无 tag/无 remote。

- 版本 35.0.0（VERSION + k3ii.__version__ + CHANGELOG）；新 `tools/doc_guard.py`（占位符守卫）、`tools/collect_receipts.py`（gate/clone 日志自动抽数）、`tools/ci_local.py`（docs/fast/full 本地分层 CI）、`tools/release_check.py`（只读发布前检查：版本/文档/collect/资产哈希/doc_guard/git/跟踪/可选便携zip）；`tests/test_d_engineering.py` 6 tests。
- 文档：`CHANGELOG.md`、`docs/PENTAX-K3II-发布前清单-v35.0-2026-12-20.md`（NO-GO for public release；未勾选项：用户批准/真实输入/干净机/真实DPI/许可补齐）、`docs/PENTAX-K3II-文档索引-v35.0-2026-12-20.md`（有效入口+阶段报告+历史快照索引）；入口 §9、验收 Phase D、README/进度同步。
- 计数：collect **684**（678+6）；源 def **670**；22 UI focused **181**；+session 198。
- **最终收据**：HEAD `1a2db2d`（04:11:23）gate **684 passed / 0 skipped / 1 warning / 370.46s**（四项 401.9s；AV149；exit0；`m116_gate_v35_d_final.txt`）；verify_evening/selfcheck/demo exit0；无字体 **204 passed, 5 skipped / 23.13s**；clean-clone（HEAD `1a2db2d`，04:12:09–04:13:20）：zip **10,720,049B** / tracked **4095** / initial **4097**，collect 684（2.09s）/ selfcheck 2.9s / focused **192**（23.1s）/ fast gate 31.1s（verify_all 19.5 / verify_lv 10.8 / consistency 0.8；四项 31.1s）/ demo 11.2s 全 exit0（`m116_clean_clone_v35_d_final.txt`）。**reviewer-v35-d 终评 Addendum-2：0 Blocker / 0 剩余 Major；B1、M1、M2 均闭环**；余 1 非阻断 Minor（未来时收据措辞与守卫盲点；收尾提交已改为完成态实据，工具模式不再追加）与 Nits。收尾 docs 提交后 doc_guard/ci docs/release_check strict 本机实跑通过；不发布。

## 12. Post-D 加固与长稳复验（m117）

> 基线 `a93cd68`；只做工具加固/长稳复验/便携重建；未发布/未上传/未签名；不改产品像素/固件/引擎。

- `ui_soak.py`：DWM `visible_bounds` 与 raw `bounds` 并记，in-work/stable 以可见外框为准；sim 工作区判据；Win32 原型/返回值；exit_code 必须0；`--replace` 保护。
- **900s 四窗 auto PASS**：180 采样、auto 180/180、4 窗稳定；WS 193.08→195.14/最高195.26MiB；Private 166.16→167.19/最高167.43MiB；CPUΔ60.61s；句柄488–494；GDI204–210；exit0。
- **120s compact125 四窗（sim1366×728）可见界 PASS**：24 采样、auto24/24；CUA 可见 bounds 全在 1366×728（main(165,8,1036×704)/float(9,2,623×470)/body(33,26,948×320)/controls(57,25,718×701)）；GetWindowRect 的 controls raw 底733>728 由不可见边框导致，raw=false 如实保留；C2 可见界声明成立。
- `build_portable.py`：zip 预检先于删旧 out、PID 临时名、README 许可句/NOTICES 一致、license 前缀；重建 artifact plan 1,883/130,609,951B、pre-manifest 1,886/130,612,174B、post-manifest 1,887/130,636,958B、zip **43,053,315B / SHA-256 491efc72…382ac1b / 1,887 entries**；verify_ok；解包 + 投毒 PYTHONPATH + `-sE` 的 info/selfcheck 全过（C4 时 e4f99069… 为历史）。
- `doc_guard.py` 未来时收据模式（默认 12 文件含 m117）；`tools/real_input_probe.py` 入库（C3 仍未验）；测试仍 684/源 def 670。
- **最终收据**：`2a3759b` gate 684/359.19s；`7f5f9a2`（reviewer-e 修复）gate **684 passed / 0 skipped / 1 warning / 358.26s**（四项388.5s；AV149；exit0 @04:56:35；`m118_gate_v35_e_7f5f9a2.txt`）；文档/注记 `9f40621`（父7f5f9a2；仅 docs/报告）后 verify/selfcheck/demo exit0、无字体 **204 passed,5 skipped / 21.63s**；clean-clone HEAD `9f40621`（04:57:40–04:58:48）：zip **10,768,969B** / tracked **4104** / initial **4106**，collect684（1.81s）/selfcheck3.0s/focused192（22.1s）/fast gate30.3s（verify_all19.2/lv10.4/consistency0.6；四项30.2s）/demo10.7s 全 exit0（`m119_clean_clone_v35_e_final.txt`）。**reviewer-v35-e Addendum-2（9f40621）：0 Blocker / 0 剩余 Major；M1、M2 闭环**；仅余非阻断 Nit 已由收尾提交补写。未发布；不外推小时级/多主题/真实菜单交互；存量限制保留。

## 13. Post-RC 扩展验证（m119/m120）

> 基线 clean `1185d08`；无产品代码/测试改动；未发布。

- `ci_local --layer full` 实际端到端 **PASS 516.3s exit0**（9 步 rc0；pytest_full356.32/verify_evening112.65 等；ignored 日志）。
- 1800s 四窗 auto soak **PASS**（360 采样/auto360/360；WS 193.05→194.95/最高195.16MiB；Private 最高167.76MiB；CPUΔ109.8s；句柄487–493/GDI204–209；raw bounds 稳定/在 work；exit0）。
- 600s forest 主题四窗 auto soak **PASS**（120 采样/auto120/120；WS 193.45→194.96/最高195.51MiB；Private 最高168.17MiB；CPUΔ35.21s；exit0）。两者仅本机 `--auto`，不外推小时级/真实交互。
- 可选 E4-lite（m120）：P-cold 读4,355/写1,256，读地址仅4真登记槽；P-resume 10M读0写0；资产不变；不改变 Phase A 全负/止损口径。产物 m119/m120、soak 6 文件、phase_a e4 脚本/输出；测试仍684。
- **3600s 四窗 auto soak PASS（m121）**：720 采样/auto720/720；WS 197.00→197.87/最高198.48MiB；Private最高168.77MiB；CPUΔ217.73s；句柄初始639→回落540平台（min539/max639）；raw/visible bounds 稳定且在 work；exit0；`ui_soak_3600.{json,csv,log}` 入库。
- **C3 重试（m121；仍未验）**：activate 后 Win32 实测探针到前台（TkTopLevel hwnd6686986）；窗口定向模拟点击不达 Tk；一次 `useSystemInput:true` 等待审批30s超时未执行；未重试/未绕过/未自写 SendInput；watchdog 正常关闭无残留；C3 真实输入仍未验证，宿主演示口径不变。产物 `m121_post_rc_final_soak_c3_retry.md`/`m121_c3_retry.log`；测试仍684。
