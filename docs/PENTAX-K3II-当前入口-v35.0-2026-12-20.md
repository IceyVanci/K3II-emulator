# PENTAX K-3 II 固件模拟器 · 当前入口 v35.0（2026-12-20 · Phase B Menu P2 + Phase C1 诊断 + Phase C2 响应式）

> **最新入口**（优先于 [v34.0 入口](PENTAX-K3II-当前入口-v34.0-2026-12-19.md) 及更早；v35.0 长程目标见 [长期自主完善计划 v35.0](PENTAX-K3II-长期自主完善计划-v35.0-2026-12-19.md)）。
> 触发：用户 2026-12-20 00:01（本机时间）要求「根据表单自主执行长程任务，持续到 09:30 再收尾」→ 建立 goal 并按计划先做 **Phase B（Menu P2）**；随后继续 Phase C / A / D。
> 基线：`9f40621`（Post-D 修订；代码/测试/doc_guard 同 7f5f9a2 gate；Post-D 收据见 §10）；当前测试 **684 项**（源文件 `def test_` 670；22 UI focused 181 passed；C4 5 + D 6 tests；Phase B 最终 gate 见 §2；Phase C1 修订后 gate 见 §5；Phase C2 修订后 gate 见 §6；Phase C3/C4 门禁/复核见 §7；Phase A 负结果见 §8；Phase D 工程化/发布准备见 §9）；报告 `_analysis/m108_v35_menu_p2.md`、`_analysis/m110_v35_c1_viewport.md`、`_analysis/m111_v35_c2_responsive.md`、`_analysis/m111_review_v35_c2.md`、`_analysis/m112_c3_real_input.md`、`_analysis/m113_v35_c4_package_soak.md`。

## 0. 现在是什么（Phase B：宿主演示菜单 P2）

- **从 P1 的 6+4 示例扩为手册 Menu List 印刷 p.20–26（PDF p.22–28）的 5 类 14 页签只读目录**：
  - Rec. Mode **A1–A4**（印刷 p.20–23 / PDF p.22–25）；Playback **B1**（p.23–24 / PDF p.25–26）；Movie **C1**（p.23 / PDF p.25）；Set-up **D1–D4**（p.24–25 / PDF p.26–27）；Custom Setting **E1–E4**（p.25–26 / PDF p.27–28）。
  - **91 个顶层行 + 60 个组内行**（`_analysis/m106_manual_menu_p2_extract.md` 对照 PDF 渲染页逐项核对；`k-3-2.txt` 文本层的字体错映射/列乱序不用于层级与默认值）。
  - 含 A1 `HDR Capture` 组 3（HDR Capture Off / Exposure Bracket Value +/-2EV / Auto Align On）与 `Image Capture Settings` 4；A2 Lens Correction 4 / D-Range Settings 2 / GPS 4；A3 Live View **6**（末项 Composition Adjust. Off）/ Electronic Level 2；A4 Instant Review 6 / Digital Preview 4 / **E-Dial Programming 13（12 曝光模式行 + Rotation Direction）** / Button Customization 3；B1 Slideshow 4；D1 **LCD Display 3** + LCD Display Settings；D2 File No. 2。
- **交互（全部宿主界面演示，不碰固件）**：
  - 非 Playback 页 MENU → 菜单（A1 起）；**Playback 内 MENU 也进菜单（B1 起）**，退出回原回放页并恢复 movie caption / 浮层状态；非菜单页原键语义不变。
  - 根页：**4WU/4WD** 选条目（循环）；**4WL/4WR** 切 14 页签（A1–A4→B1→C1→D1–D4→E1–E4→A1 跨类别循环；宿主替代真机 Q/R 的演示，页签切换重置到首行/清提示）；**4WOK**：`Image Capture Settings` 进 4 项可调子菜单；含组子项的行打开只读 detail 子页（最多 E-Dial 13 行，7 行窗口滚动）；无子项行只给 `read-only catalog row` 提示。
  - Image Capture Settings 子菜单：**4WL/4WR** 调 `format / jpeg_pixels / jpeg_quality` 三个 HostParams（即时生效、±1、端点不动；RAW File Format 仅 PEF 示例）；4WOK 确认回 root；MENU 取消回 root。
  - 只读 detail 子页：4WU/4WD 选子项（循环）；4WL/4WR/4WOK 仅提示只读不改值；MENU 返回 root（保留页签/父行）。底部软键/提示行/页脚标注 `read-only` / `host demo menu P2`。
  - MENU：子页/只读子页取消回 root（清提示）；root 退出回进入前页面（panel 保留 C/LV 变体 caption；Playback 恢复 page/caption/内部选项状态）。
- **屏幕**：宿主 PIL 480×320；顶部 5 类图标当前类别橙色 + 对应页签数（1–4）高亮 + 类别/页序号（如 `Rec. Mode 2/4`）；7 行窗口；只读组子页与可调子菜单各自版式；footer 标 `host demo menu P2 · layout manual print p.19 (PDF p.21) · catalog print p.20-26 (PDF p.22-28)` + `not firmware pixels / not live camera settings · only Image Capture Settings has host edits`。
- **未改**：旧 status / panel（A·LV·C）/ select / liveview / Playback 画面与默认像素（仅 menu 像素新增/变化）；键条仍 13 键 7+6；主窗固定 1034×1293；固件/镜像/检查点/引擎/逆向后基线全部未动。
- **测试**：collect **648**（634 + 14）；源 def **634**；19 UI focused **156 passed**；`test_ui_hostmenu.py` 12 + `test_ui_realscreen_menu.py` 13 = 25 passed；隐藏 Tk 直调 smoke + 可见 Tk `event_generate('<Button-1>')` 绑定 smoke 均过（本地 `_analysis/refs` ignored；覆盖 13 键布局、A1 子菜单改值/确认、跨类别回绕 E4、A2 只读 detail、A4 E-Dial 13 行回绕、Playback B1→pb_std 恢复、帮助文本）；最终全量 gate / clean-clone 收据见 §2 / 收口。
- **布局预算（reviewer/Phase C 侦察发现并修）**：P2 初版菜单 root `reqW=1240 reqH=1310`、caption 宽 1220（> 主窗 1034，help 346），经缩短 caption/root help/更新 legend 后实测 **MAX_REQ=1293、MAX_REQ_W=1017、captionW=997、helpH=329**，与 v34.1 主窗预算一致（`_analysis/m108_layout_budget.txt`）。

## 1. 怎么试

1. `python run_ui.py --realscreen --auto --float-monitor --body-window --controls-window`（或只 `--realscreen`）。
2. 点 **MENU** → 菜单 A1：将看到 `Exposure Mode`（默认 P，手册条件项）、`Memory Card Options`、`Image Capture Settings`、`AF Assist Light`、`Digital Filter`、`HDR Capture`、`Pixel Shift Resolution`。
3. 按 **4WR** 依次切 A2→A3→A4→B1→C1→D1→D2→D3→D4→E1→E2→E3→E4→A1；顶部类别图标/页签高亮随动。**4WL** 反向。
4. A2 首行 Lens Correction：4WOK 进只读子页（Distortion Correction / Peripheral Illumin. Corr. / Lat-Chromatic-Ab Adj / Diffraction Correction，默认 Off/Off/On/On）；4WU/4WD 移动；4WL/4WR/4WOK 仅提示只读；MENU 回 root。
5. A4 第 3 行 E-Dial Programming：4WOK 进 13 行只读子表（P/Sv/Tv/Av/TAv/M/B/X + 4 个 `[movie-camera icon]` 模式行 + Rotation Direction）；4WU 从 P 回绕到 Rotation Direction（窗口滚到 7–13/13）。
6. A1 第 3 行 Image Capture Settings：4WOK 进可调子菜单；4WD 选 JPEG Recorded Pixels；4WR → 14M、4WL → 24M；4WOK 确认（回 root 提示 confirmed…）；子菜单 MENU 取消回 root；root MENU 退出。
7. 任意页点 **PLAY** 进 Playback（Standard/Detailed 等）→ 点 **MENU**：进入 B1（标题 Playback，6 行 Slideshow/Quick Zoom/...）；4WOK 进 Slideshow 只读 4 子项；MENU 回 root，再 MENU 退回原 Playback 页与 caption。

## 2. 验证摘要

- **测试**：collect **648** / 源 def **634**；focused 19 UI 文件 **156 passed**；`test_ui_hostmenu.py` + `test_ui_realscreen_menu.py` 25 passed；+session 17 passed（见最终 gate）。
- **全量 gate 初轮（HEAD `a6b2e9e`，00:38:46）**：646 passed / 416.35s / 四项 457.9s / AV149 / exit 0（`_analysis/m108_gate_v35_b.txt`）。
- **全量 gate 最终（HEAD `c639601`，2026-12-20 01:04:02 本机）**：**648 passed, 0 skipped, 1 warning in 385.76s**（pytest 386.5s；verify_all 20.6s；verify_lv 11.2s；consistency 0.8s；四项 **419.0s**；AV 噪声 149；wrapper exit 0；`_analysis/m108_gate_final.txt`）。
- **辅助最终（HEAD `c639601`）**：verify_evening exit 0（全部通过）、`run_ui.py --selfcheck` exit 0（全部通过）、`run_demo.py --fast` exit 0；无字体（20 UI/session 文件）**168 passed, 5 skipped in 8.14s** exit 0（`m108_verify_final.txt` / `m108_selfcheck_final.txt` / `m108_demo_final.txt` / `m108_nofont_final.txt`）。
- 隐藏 Tk smoke：本地 `_analysis/refs/v35_menu_click_smoke.py`（`_on_key_click` 直调；非 Tk 绑定）与 `v35_menu_event_smoke.py`（可见 Tk `event_generate('<Button-1>')` 绑定路径）均通过；日志 `m108_v35_click_smoke.txt` / `m108_v35_event_smoke.txt`。**两者均为本地 ignored 证据，不是 OS 真实鼠标/键盘输入；clean clone 不能直接重放（关键断言见 m108 §4）。**
- 视觉（宿主 PIL，480×320）：[接触表](images/k3ii-v35-menu-contact-sheet.png)（第一行 Lens Correction 只读 / E-Dial 只读 7–13/13 / Image Capture 子菜单 / Playback B1；第二行 A1/A2/A4/D1 根页）；单图 `docs/images/k3ii-v35-menu-{a1-root,a2-root,a4-root,d1-root,playback-b1,a2-lens-readonly,a4-edial-readonly,image-capture-submenu}.png`。
- **最终 clean-clone（HEAD `c639601`）**：zip **10,175,027 B**；tracked 4045 / initial 4047；collect **648（1.82s）**、selfcheck OK（3.0s）、focused **156 passed（9.0s）**、fast gate 32.9s、demo 11.7s；全部 exit 0（`_analysis/m108_clean_clone_final.txt`）。
- **独立复核**：`reviewer-v35-b` 初轮 0 Blocker / 2 Major / 5 Minor / 3 Nit；修复后 addendum（`_analysis/m108_review_v35_b.md` §7）**0 Blocker / 0 新 Major；2 Major 全部闭环；5 Minor 中 M1–M4 已修、M5 已记录；3 Nit 已处理；未发现新功能问题**。唯一新 Nit（时点：README 648 全绿时最终 gate 未跑）已由上述最终 gate 实跑闭环。

## 3. 诚实边界（必读）

- 菜单是**宿主演示**：版式意象来自手册印刷 p.19（PDF p.21）；条目/默认值来自菜单表印刷 p.20–26（PDF p.22–28）的表格摘录，**不是真机菜单树、不是实时相机设置、不是固件像素**；所有动作/改值只作用于宿主界面/HostParams。
- **不是完整复刻**：图标型默认值（JPEG 像素 `[boxed L]`、品质 `[3 filled stars]`、Movie Capture `[FullHD]/30p`、E-Dial 4 个电影摄影机图标模式行）以 ASCII 描述；长句默认（A4 Memory 等）和纯动作/空默认显示 `-`；`Language/W` 是印刷 `Language/言語` 的 ASCII 占位（Arial 无 CJK）；E-Dial 默认三元组按渲染页以 ASCII `->P`/`P LINE` 归一化。
- **Custom Setting 页签命名**：文本层/ToUnicode 与项目既有口径为 **E1–E4**；m106 发现 PDF 渲染字形/个别正文似显示 `C1–C4`（字体异常，内容边界清晰）。本实现保留 **E1–E4** 避免与 Movie C1 冲突，并在报告记录该异常，不声称已解官方命名差异。
- A1 的 `Exposure Mode`（手册 *1 仅在 U1/U2/U3 等模式出现）在目录中始终展示，默认 P；`Memory Card Options / AF Assist Light / Digital Filter / HDR Capture / Pixel Shift Resolution` 等 A1 行值沿用 P1 的宿主示例/HostParams 口径（如 `1 / ON / OFF / HDR AUTO`），不全是手册默认原文（如手册 `Sequential Use / On / No Filter / Off`）——报告逐条列出。
- **根值与只读 detail 值可不一致**：A1 根页 HDR 跟随 HostParams（默认显示 `HDR AUTO`），进入 HDR Capture 只读 detail 显示手册默认 `Off`；detail 是手册默认/示例（非实时设置），不保证与根页宿主示例一致。
- 没有发布、没有改固件/镜像/检查点/引擎、没有写真实固件 UI；不宣称真机菜单可达或真实拍摄。

## 4. 文档地图

- v35.0（本入口、[收口](PENTAX-K3II-收口-v35.0-2026-12-20.md)、[自主推进](PENTAX-K3II-自主推进-v35.0-2026-12-20.md)、[最终验收](PENTAX-K3II-最终验收-v35.0-2026-12-20.md)）；报告 `_analysis/m108_v35_menu_p2.md`；独立复核 `_analysis/m108_review_v35_b.md`；手册提取 `_analysis/m106_manual_menu_p2_extract.md`；Phase A 侦察 `_analysis/m107_phase_a_scout.md`；Phase C 侦察 `_analysis/m109_phase_c_recon.md`；旧 v34.2 [修复](PENTAX-K3II-修复-v34.2-2026-12-19.md)。
- 历史：[v34.0 入口](PENTAX-K3II-当前入口-v34.0-2026-12-19.md)、[v34.0 收口](PENTAX-K3II-收口-v34.0-2026-12-19.md)、[最终验收 v24–v33](PENTAX-K3II-最终验收-v24-v33-2026-12-19.md)。

## 5. Phase C1（视口纯逻辑 + 工作区/DPI 离屏诊断；reviewer 修复后）

- **新 `k3ii/ui/viewport.py`**（仅 ctypes/math/os/sys；不 import Tk/PIL/unicorn/固件）：screen（Win32 GetSystemMetrics）；work area（SystemParametersInfoW SPI_GETWORKAREA；本机实测 2560×1392，任务栏 48px）；DPI ratio（root.winfo_fpixels('1i')/96 或 GetDpiForSystem/96）；`resolve_ui_scale`（auto/显式 0.75–2.0；API，非 CLI）；`classify_viewport`（full/compact；**窗框宽 16 已计入：full 边界 1066×1349**）；`fit_main_size`（客户区尺寸 `min(1034,w-16-2m)`×`min(1293,h-40-2m)`，不放大）；`clamp_point/clamp_positions`（能放入但放不下双留白时收缩该轴留白；仅超出工作区时贴左/上并保留溢出事实）；`parse_sim_workarea`/`normalize_work_area`（严格输入校验）；`work_area_for_root`；`viewport_info`（schema ui-viewport-v1；含 screen_source/work_area_source）。
- **新 `run_ui.py --ui-info [--sim-workarea WxH]`**：在导入 TkApp/实例化/启动 EmulatorSession、检查镜像/检查点之前返回；不建窗、不启动引擎、不读镜像；`k3ii/ui/__init__.py` 改 PEP 562 惰性导出——**诊断链不加载 unicorn/Tk/PIL/session**（运行时 sys.modules/audit hook 测试）；旧 `from k3ii.ui import EmulatorSession` 仍可用。空/非法/孤立 `--sim-workarea` 均退出 2。本机输出：screen/source win32 [2560,1440]、work_area/source win32 [0,0,2560,1392]、dpi_ratio 1.0、ui_scale_effective 1.0、full、fit_main [1034,1293]、simulated false。模拟 1366×728：compact、fit [1034,672]、work_area_source simulated、simulated true。
- **测试**：新 `tests/test_ui_viewport.py` **10 tests**（chrome 宽 full/fit 边界 1066×1349 与 992/768 等；scale auto/显式/round/非法；严格 parse/normalize；clamp 边界/偏移/超出工作区；fake/override/host 探针；info 来源与 DPI 关系式；AST 无依赖；包惰性导出+旧导入；CLI 无资产隔离目录 + sys.modules/audit hook + 空/非法/孤立退出 2 + help）。collect **658**（648+10）；源 def **644**；20 focused 文件 **166 passed**。
- **reviewer-v35-c1**：`_analysis/m110_review_v35_c1.md`（初轮 0 Blocker / 2 Major / 6 Minor / 5 Nit）。修复：M1 chrome 宽；M2 惰性包初始化+运行时审计/无资产测试；m1 clamp、m2 空 sim、m3 文档（C1 无 `--ui-scale` CLI）、m4 严格校验、m5 隔离/运行时测试、m6 DPI 关系式；N1/N2/N4 同步。addendum：M1/M2 及 m1–m6/N1/N2/N4 闭环，0 新 Blocker/Major（余 N6/N7 已在 C2 修）。
- **边界**：C1 是**纯逻辑/只读诊断**，**尚未改变真实窗口大小/布局**；C1 没有 `--ui-scale` CLI（纯函数/诊断字段已备；C2 才新增并应用 Tk scaling/尺寸）；`--sim-workarea` 是显式模拟（simulated:true），不等价真实 125%/150% DPI 屏；C2 才接入主窗 fit/compact、面板工作区安全布局/多列与位置 clamp。不写固件/检查点/引擎，不改旧屏像素。
- **收据**：初轮 `d8cf23c` gate 657 passed/427.86s 等为修复前历史；**修订后提交 `b28ad24`**；全量 gate（HEAD `b28ad24`，01:55:02）：**658 passed, 0 skipped, 1 warning in 438.28s**（四项 476.0s；AV149；exit0；`_analysis/m110_gate_c1_final.txt`）；辅助 verify_evening/selfcheck/demo exit0、无字体 178 passed,5 skipped（9.58s）；clean-clone HEAD `b28ad24`：zip 10,215,045B / tracked4049 / initial4051，collect 658（2.40s）/ selfcheck 3.6s / focused 166（12.7s）/ fast_gate 41.7s / demo 15.0s 全 exit0（`m110_clean_clone_c1_final.txt`）。reviewer-v35-c1 addendum：M1/M2 及 m1–m6/N1/N2/N4 闭环，0 新 Blocker/Major；余 N6/N7 两个校验/docstring Nit 在 C2 修。

## 6. Phase C2（响应式主窗 + 安全面板排布 + `--ui-scale`；reviewer 复核通过）

- **`plan_responsive`**（viewport.py 纯函数）：chrome 16×40 计入；full=`1034×1293+8+8` 左对齐留右侧面板空间；compact 仅工作区不足时水平居中（1366→`1034×672+158+8`；1024→`992×712+8+8`）；显式 `--ui-scale` 或 auto DPI≠1 触发 compact（滚动容纳放大字体）但工作区 full 时仍左对齐。
- **TkApp 响应式**（仅 main_size/sim/非auto scale）：full 模式实际内容/像素不变，主窗移到工作区留白 (8,8)；compact 模式创建 Canvas + 纵/横滚动条 + 内容 Frame，全部主窗口控件（bar/screen/caption/keys/help/dials/params）进入滚动宿主；标题追加 `· 模拟工作区 W×H`（sim 时），状态栏启动提示「紧凑布局…可滚动；模拟工作区…；UI 缩放…」（真实可见 125% 截图已确认）；`--ui-scale` 通过 `tk scaling=96/72×scale` 真正生效。M4：拨轮/参数值 `<MouseWheel>` 绑定返回 `"break"`，root 滚动宿主再按 widget 跳过，滚轮不会误改值+滚页；M2 验证用 alpha=0 已映射窗口测真实 canvas/xview/yview。
- **`panel_layout.py`+`arrange_panels`（reviewer-v35-c2 修复）**：响应式模式把 Tk **客户区** anchor（真实 (16,39,1034,1293)）经 `expand_client_anchor` 保守扩为外框，再在 work 内校验；旧单列合法保留 legacy，否则 `pack_region` 2D 打包（面积最小/高最小/稳定序）→ tile_right / tile_left / tile_work / cascade_work。**anchor 与 work 求交**（M1）：anchor 全在 work 外不选侧边，退 tile_work/cascade，输出全部在界；tile 模式返回前逐窗校验在界且不压可见 anchor；legacy 校验 anchor 在界/整数位置/正尺寸/不重复；gap<0 拒绝。真实 2560×1392 三面板（修订后 02:27 复测）：**main bounds (15,8,1036×1325)、float (1068,7,515×440)、controls (1586,7,587×658)、body (1068,668,790×312)**；全部在工作区内、无叠、不压主窗外框（主窗右缘1051→float 1068；float 右1583→controls 1586；controls 底665→body 顶668）。非响应式旧模式完全走旧坐标/旧 anchor/旧行为（恢复 clamp 也仅响应式生效）；cascade 文案如实说明超大窗可贴边溢出。
- **CLI**：`--ui-scale auto|0.75..2.0`、`--sim-workarea WxH`（`--ui-info` 或 `--realscreen`；其它 exit2）；非法/非有限 scale 启动前 exit2；`--ui-info` 输出 `ui_scale_effective`。C1 N6/N7 同步修复（round docstring、拒绝 Mapping/set/下划线/带符号 sim、纯数字 WxH）。
- **测试（reviewer 修订后）**：新 `test_ui_panel_layout.py` **8** + `test_ui_c2_responsive.py` **7**（含 5 个已映射 alpha=0 子进程隐藏 TkApp 场景、M1 外置 anchor、M4 滚轮不抢拨轮/参数、CLI 无效参数运行时审计无 Tk/引擎/资产）；`test_ui_viewport.py` 仍 10（N7 内加断言）。collect **673**（658+15）；源 def **659**；22 UI focused **181 passed**；+session 17 = 198 passed。
- **实测证据**：真实 CUA 截图 [全屏 100% 主窗](images/k3ii-v35-c2-full-main.png)、[控制窗](images/k3ii-v35-c2-full-controls.png)、[紧凑 1366×728 模拟 + 125%](images/k3ii-v35-c2-compact-1366x728-s125.png)；映射隐藏 Tk（M2 修复实测）：sim1366 根窗 `1034x672+158+8`、**canvas 1017×655 mapped**、content 1017×1276、yview [0,.5133]→[.4934,1]；sim1024 canvas 975×695；125% content 1024×1449、xview [0,.9932]→[.0068,1]、yview [0,.4520]→[.5480,1]；150% content 1218×1739、xview [0,.835]→[.165,1]、yview [0,.3767]→[.6233,1]；full+1.25 content 1033×1449、xview [0,.9845]→[.0155,1]；菜单打开后 content/region 1017×1293、yview 可到底。
- **边界**：只改宿主 Tk 窗口/字体/滚动/位置；不改固件/镜像/检查点/引擎/示意屏像素；`--sim-workarea`/`--ui-scale` 显式模拟并在标题/状态/JSON 标注；未验证真实 125/150% DPI 显示器；CUA 滚动尝试 FOREGROUND_REQUIRED 未重试（滚动可达由已映射隐藏 Tk 断言+可见滚动条证明）；极小屏四窗面积不足会 tile_work（覆盖主窗但面板互不叠）或 cascade（左上贴边，超大窗允许溢出）；不谎称无叠。真实 SendInput/C3 被 FOREGROUND_DENIED 拒绝，未绕过；打包与长稳/C4 在 C2 时点未做（见 §7）。
- **reviewer-v35-c2（`m111_review_v35_c2.md`）**：初轮 0 Blocker / 4 Major / 6 Minor / 4 Nit；修订：M1 anchor∩work+inside 校验/外置 anchor→tile_work/cascade + 5 组测试；M2 alpha=0 映射探针断言真实 canvas/xview/yview/菜单滚动；M3 客户区 anchor 扩外框+重测 bounds；M4 三处控件绑定 `"break"`+root guard+高精度步长+单测；Minor 旧模式零影响条件化、cascade 文案、legacy 严格性、CLI 运行时审计、恢复 Tk scaling、重复 id/负 gap。addendum：M1–M4 全部闭环，0 Blocker/0 剩余 Major（见下）。
- **reviewer-v35-c2 addendum**：M1–M4 全部闭环，**0 Blocker / 0 剩余 Major**；840 组纯几何 BAD 0；余 5 条 Nit/Minor 不阻断（pack_region 重复 id 返回 None、event_generate 未跑真实滚轮—C3 前台限制、固定 chrome 高 DPI 未验、alpha=0 探针 sleep 固定、口径小项）。
- **收据（修订后）**：提交 **`94b282e`**（14 files +472/−145）；全量 gate HEAD `94b282e` @02:48:25：**673 passed, 0 skipped, 1 warning in 351.74s**（pytest 352.9s；verify_all 19.1s；verify_lv 10.2s；consistency 1.3s；四项 **383.5s**；AV149；exit0；`_analysis/m111_gate_v35_c2_final.txt`）；辅助 verify/selfcheck/demo exit0；无字体 **193 passed, 5 skipped in 16.80s**；clean-clone HEAD `94b282e`（02:49:13–02:50:23）：zip **10,520,665B** / tracked **4058** / initial **4060**，collect **673（2.24s）** / selfcheck 3.4s / focused **181（18.4s）** / fast gate **34.1s**（verify_all 20.9 / verify_lv 11.5 / consistency 1.6；四项 34.0s）/ demo 11.8s 全 exit0（`_analysis/m111_clean_clone_c2_fix_final.txt`）。初轮 `95cbde6`（670/435.67s/clean 全过）为历史。C1 Nit N6/N7 已修复；真实 OS 输入 C3 负结果见 m112，未冒充。

## 7. Phase C3 / C4（真实输入负结果 + 便携评估 + UI soak；reviewer 复核通过）

### 7.1 C3 真实输入 smoke（负结果，未绕过）

- 可见探针 `TkApp` 实际窗口 + 日志；CUA 后台 `win.click([606,465])` 返回 dispatched=true 但 `RealStatusSource.handle_key` 无记录、截图 hash 不变；`app.activate()` 返回 **FOREGROUND_DENIED**（Windows 拒绝前台）；按规则未绕过/未重试/未用脚本伪造输入；CUA scroll 早前也是 FOREGROUND_REQUIRED。
- 结论：真实 SendInput/UIA/CUA 系统点击本会话**未验证**；不写通过；需用户将窗口置前台后重跑；内部 Tk 路径/映射隐藏 Tk 滚动证据另见 B/C2，不冒充真实输入。报告 `_analysis/m112_c3_real_input.md`，日志 `_analysis/m112_c3_input_probe.log`。

### 7.2 C4 便携打包评估（不发布）

- `tools/build_portable.py`：实际构建离线完整 CPython 3.13.12+Tcl/Tk+unicorn 2.1.4+Pillow 12.1.1 目录/zip（非 PyInstaller；`find_spec` 无 PyInstaller；非 embeddable）。目录 `_analysis/refs/portable_v35/PENTAX-K3II-v35.0-portable`（ignored 本地产物），plan 1,878/130,578,184B；manifest 前 **1,881 文件 / 130,580,267 B**，含 manifest **1,882 文件 / 130,605,051 B（≈124.55 MiB）**；zip `PENTAX-K3II-v35.0-portable.zip` **43,038,909 B（≈41.05 MiB）**，SHA-256 `e4f99069f672501b09c4a3873cef3094d1a4a396520fea067e964276f2885765`（1,882 entries；`_analysis` 仅 p0_image.bin，无验证产物）。`p0_image.bin` 必需（16.8MB，已带）；`boot.k3s` 可选（已带 1 个）；**不含 Windows 字体**（许可）；不含 docs/tests/refs/其余 site-packages；`PORTABLE_THIRD_PARTY_NOTICES.txt` 记录 unicorn wheel 无独立 license 文本的缺口（Pillow licenses/LICENSE 已带）。
- 实证：manifest `verify_ok=true`；内置 3 条验证命令均 `-sE -B` rc0（import 版本/`--ui-info`/`--selfcheck`），验证后自动清理 `frame_selfcheck_*.png` 再统计/manifest/zip；便携 `python -sE -B -c import unicorn,PIL,tkinter` rc0（prefix=便携目录，版本 2.1.4/12.1.1）；便携 `--ui-info`（含 sim1366+1.25 → compact/1034×672/effective1.25）rc0；便携 `--selfcheck` rc0 全部通过；便携真实 `--realscreen --sim-workarea 1366x728 --ui-scale 1.25 --screenshot` rc0，1034×672 PNG（`docs/images/k3ii-v35-c4-portable-compact-s125.png`）；zip 解包到新目录并故意投毒 `PYTHONPATH=C:\nonexistent_poison_path`，`-sE -B --ui-info`/`--selfcheck`/`--screenshot` 仍 rc0 全过。
- `run_ui.py` stdout/stderr None guard：`tests/test_c4_tooling.py` 用 DETACHED_PROCESS|CREATE_NO_WINDOW 真实 pythonw 包装器确认 `sys.stdout is None` 与 `sys.stderr is None` 都为 True，runpy `--ui-info` rc0、`--ui-scale 9` rc2；**reviewer M1 后不再以管道 capture 假验 None**。安全（M3）：--replace 仅允许带 portable-build-v1 manifest 的旧目录/空目录；拒绝项目根/其父/盘符根；拒绝覆盖无同名工具 manifest 的任意 zip；拒绝 zip 在 out 内；zip 先写 tmp 再 replace；测试覆盖。未双击 bat 交互起窗、未在无 Python 干净机/非 Windows 验证；未签名/未上传/未发布。

### 7.3 C4 UI soak（真实四窗 `--auto`）

- `tools/ui_soak.py`（stdlib+ctypes Win32；无 psutil 运行期依赖）：真实 `run_ui.py --realscreen --auto --float-monitor --body-window --controls-window --ui-theme origin`；5s 采样、3s settle；EnumWindows/GetWindowRect、GetProcessMemoryInfo/GetProcessTimes/句柄/GUI resources、`_analysis/frame*.png` mtime+hash。**reviewer M2 后加固**：window_counts 保留空窗采样、任一采样窗数≠4/1 即 fail；中途死亡/单采样存活但 metrics 缺失 fail；auto 阈值 `max(2,N−1)`（至多容忍 1 个边界未命中）；30/90/300 原样本用加固 summarize 复算仍全 PASS（6/6、18/18、60/60、window_counts 全 4）。
- 结果（全 PASS）：30s 6 采样 auto 6/6；90s 18 采样 auto 18/18；300s 60 采样 auto 60/60；每次采样均 4 窗（window_counts 全 4）且 bounds 稳定全在 work 2560×1392（GetWindowRect 含不可见 resize border：main[8,8,1050×1332]/float[1061,7,529×447]/body[1061,668,804×319]/controls[1579,7,601×665]）。
- 资源：WorkingSet 首→末/最高：30s 193.24→194.22/194.63，90s 193.54→194.82/194.99，300s 193.09→194.82/194.86 MiB；Private：30s 165.98→166.98/167.29，90s 166.81→167.33/167.62，300s 165.86→167.09/167.27 MiB；CPU Δ：1.55s/6.41s/20.17s；句柄 491–494、GDI 204–210（平台期，未见持续增长）。产物 `_analysis/soak_v35/ui_soak_{30,90,300}.{json,csv,log}` 共 12 文件**已入库**（非 ignored；含首轮 hash-only 误报历史）。
- 诚实：auto 帧按 1.5s 写 PNG，但示意屏视觉字节相同（hash 不变，mtime 变）；首轮 30s 仅看 hash 误报 0（保留 `ui_soak_30_initial_metric.*` 旧度量历史，缺 auto_update_samples），已修为 mtime+hash 并统计采样命中；soak 不合成输入/不点菜单（C3 前台拒绝），证明自动帧连续/窗口稳定/资源趋势，不证明菜单真实点击，不外推小时级无泄漏。加固 summarize 后未重跑长稳（仅判定逻辑加固，原样本复算全 PASS）。报告 `_analysis/m113_v35_c4_package_soak.md`、reviewer `_analysis/m113_review_v35_c4.md`。
- `tests/test_c4_tooling.py` **5 tests**（soak self-test/dry-run、summarize 失败路径强化、便携 check-only 计划/资产/排除、detached pythonw 真 None guard、build safety replace/zip/缺镜像）→ collect **678**（673+5）；源 def **664**；22 focused 181；+session 198。

### 7.4 收据

- **reviewer-v35-c4 初轮**（`m113_review_v35_c4.md`）：**0 Blocker / 3 Major / 9 Minor / 8 Nit**；修订：M1 detached pythonw 真 None、M2 空窗/中途死/metrics 缺失/auto 阈值、M3 `--replace/--zip` 安全；Minor `-sE` 隔离/验证自检产物清理/notices/许可缺口/安全边界/加固 summarize。
- **reviewer-v35-c4 addendum**：**M1–M3 全部闭环；0 Blocker / 0 剩余 Major**；余非阻断 6 Minor+2 Nit（proc_metrics 返回值检查、PORTABLE_README 许可措辞、replace 先删后验 zip、tmp 名、csv_contract 名/环境断言、zip 非可复现；详见 m113 §6/§7）。
- 初轮提交 `266df44`（gate 677 passed/364.82s/四项396.3s/AV149/exit0）为历史。**修订后提交 `70db64a`**（10 files +294/−71）。
- **修订后全量 gate**（HEAD `70db64a`，03:29:55）：**678 passed, 0 skipped, 1 warning in 361.92s**（pytest 362.6s；verify_all 19.7s；verify_lv 10.4s；consistency 0.8s；四项 393.5s；AV149；exit0；`_analysis/m113_gate_v35_c4_final.txt`）；**辅助/无字体**：verify/selfcheck/demo exit0，无字体 **198 passed, 5 skipped in 17.24s**；**clean-clone**（HEAD `70db64a`，03:30:40–03:31:45）：zip **10,640,722B** / tracked **4077** / initial **4079**，collect 678（2.17s）/ selfcheck 3.0s / focused **186**（18.2s）/ fast gate 30.8s（verify_all 19.5 / lv 10.5 / consistency 0.8；四项 30.7s）/ demo 10.8s 全 exit0（`m113_clean_clone_v35_c4_final.txt`）。

## 8. Phase A 只读时间盒结果（E1/E2/E3 全负；不再推进自然调度解锁）

> 2026-12-20 03:34–03:37 本机，基线 `7df423d`（C4 最终收据）。只读资产（运行前后 sha256/mtime 不变）；只新增 `_analysis/phase_a/` 脚本/输出与报告 `_analysis/m114_phase_a_results.md`；不改固件/镜像/检查点/引擎/产品 UI/测试。

- **E1 投递归因（0x0212A810；handle=r1, mask=r5；tick=handle128/mask0x02）**：
  - P-cold：执行 3,539,094 后 `idle-wfi`（未耗尽 20M），N=2 非 tick：handle0x14/0x16、mask0x80000000、SVC mode、LR0x215203C、r0事件表基址0x40A01808；ring 经 0x212a7dc…→0x212a810；target105/106/107=0。
  - P-resume：+20,000,000（1.14e9→1.16e9），ticks11,399→11,599（+200），wall2.7s；N=105：**100 tick (handle128,mask0x02)** + **5 非 tick**：handle60/mask0x80000×2、handle121/mask0x04×2、handle126/mask0x04×1；全 SVC mode/LR0x215203C；**target 105/106/107 命中 0**；三对象位图0；commit0。
  - 判定：稳态窗口仅 tick 与固定小集合非 tick；无显示三兄弟工作位生产者；负。
- **E2 C-Core 诊断态 2,000,000 条（非真机；跳过 SCTLR）**：交班0xA55A5AA5；2M/20块/停因 count/wall1.91s；SVC{2:1445}、sctlr_skips1；里程碑 23/16,485/418,334/418,335/418,336/418,337 与 E41 一致；**服务/事件/显示/按键 PC 与内存写全部 0**；位图0/0/0；`[0x4041E87C]=0` 原样记录但不构成阳性解锁；入库脚本复跑一致；负。
- **E3 强制投 105(0x04)/106(0x01)/107(0x01) 上限**（宿主反事实，非自然）：POST_VERIFY 全 True，紧接位图 [4,1,1]/slot state[1,1,1]；继续 +20M（wall41.96s，ticks+200）后：DPU 写 7,088 次全在 offset0x500（bit0x200 触发）、DISPLAY_STATE 7,088 次；**commit 0x2080001C=0、layer_upload 4D14/4D40=0、UI14=0、draw_string/present/API/drv=0、descriptor=0、handle 仍0xFFFFFFFF**；仅 watch 0x024F3C20×1/0x02714D8C×1；最终 slot[2,1,1]/位图[0,2,1]；负。对照 10M 无注入全 0。
- **决策**：按 m107 §4.2 全负分支，Phase A 在零补丁只读约束下不可解锁；两层独立缺失（A9 工作位生产者缺位 + 显示服务/驱动状态/对象初始化），C-Core 诊断继续跑也不补。停止 A 线新假说；E4 可选静态映射未做；不修改产品/基线、不声称自然出帧/真机菜单；继续 Phase D 工程化/收尾。产物：`_analysis/phase_a/`（3 脚本 + 3 UTF-8 输出）、`_analysis/m114_phase_a_results.md`。

## 9. Phase D 工程化 / 发布准备（不发布；release-candidate 证据）

> 2026-12-20 03:40 起；基线 `5ed8bf9`（Phase A）。只做本地工具/版本/文档与只读检查；未发布/未上传/未签名/无 tag/无 remote；不改产品像素/固件/引擎/基线。

- **版本/变更日志**：`VERSION`=`35.0.0`、`k3ii.__version__`=`35.0.0`、`CHANGELOG.md` `[35.0.0]`（未发布）；含 Phase B/C1/C2/C3/C4/A/D 摘要、哈希与负结果。
- **`tools/doc_guard.py`**：扫描当前有效文档（README/CHANGELOG/VERSION + docs/*v35.0-2026-12-20.md + `_analysis/m114/m115` 活跃报告），拒绝占位符/回填/复核残留（具体模式见工具内 PATTERNS，不在文档重复字面）；`--json` schema doc-guard-v1；显式位置参数可扫描任意文件；命中退出1。
- **`tools/collect_receipts.py`**：从 gate/clone 日志（UTF-8/UTF-16）自动抽取 pytest passed/skipped/warnings/seconds、collect、四项耗时、verify_all/verify_lv/consistency、AV行、wrapper exit/elapsed/at、clone HEAD/步骤/collect；`--json|--md`；默认读 m113 final 日志；防手工填数。
- **`tools/ci_local.py`**：本地分层 CI：docs（doc_guard+consistency+m41_doc_audit）、fast（docs+22 UI focused+C4 5+session）、full（docs+全量 pytest+verify_all+verify_lv+verify_evening+selfcheck+demo_fast）；隔离 TEMP/PYTHONPATH；`--dry-run/--list/--json/--out`；缺 p0_image 时 fast/full 明确退出3；无网络/不上传。
- **`tools/release_check.py`**：只读发布前检查（schema release-readiness-v35）：版本三处一致、必需文档、doc_guard、collect 与入口/README 数字、p0_image/boot.k3s sha/大小、git 干净/分支/跟踪安全（不含字体/zip/k3s/p0_image；clean-clone 非 git 自动 skip）、可选便携 zip 对 manifest 校验；`--strict` blocker 退1；`--write-report` 写本地 JSON；不发布/不联网。
- **文档收敛/发布准备**：`docs/PENTAX-K3II-发布前清单-v35.0-2026-12-20.md`（NO-GO for public release：用户未批准、C3 真实输入未验、C4 便携未在无 Python 干净机/非 Windows/未双击 bat、真实 DPI 未测、许可文本缺口、AV149；资产 sha/许可/命令/未勾选项）；`docs/PENTAX-K3II-文档索引-v35.0-2026-12-20.md`（有效入口/阶段报告/截图/数据/历史快照索引）；`CHANGELOG.md`、`VERSION`。
- **测试**：`tests/test_d_engineering.py` **6 tests**：doc_guard 默认通过/坏占位符命中/好文件；collect_receipts 合成 gate+clone/UTF-16；ci_local 分层列表+dry-run+实际 docs 层；版本/CHANGELOG 一致；release_check schema/资产/计数/伪造 zip 必须 fail；工具 AST 无网络/发布调用。→ collect **684**（678+6）；源 def **670**；22 UI focused **181**；+session 198。
- **收据**：初轮 `b11ca43` gate 684 passed/370.21s（历史；日志 `m116_gate_v35_d_initial_b11ca43.txt`）；af3240e gate 684/371.15s（`m116_gate_v35_d_af3240e.txt`）；**最终 HEAD `1a2db2d`（04:11:23）：684 passed, 0 skipped, 1 warning in 370.46s（pytest 371.2s；verify_all 19.5s；verify_lv 10.4s；consistency 0.7s；四项 401.9s；AV149；exit0；`_analysis/m116_gate_v35_d_final.txt`）**；辅助 verify/selfcheck/demo exit0；无字体 **204 passed, 5 skipped in 23.13s**（`m116_nofont_d.txt`）；clean-clone HEAD `1a2db2d`（04:12:09–04:13:20）：zip **10,720,049B** / tracked **4095** / initial **4097**，collect **684（2.09s）** / selfcheck 2.9s / focused **192（23.1s）** / fast gate **31.1s**（verify_all 19.5 / verify_lv 10.8 / consistency 0.8；四项 31.1s）/ demo 11.2s 全 exit0（`m116_clean_clone_v35_d_final.txt`）。**reviewer-v35-d 终评（Addendum-2，1a2db2d）：0 Blocker / 0 剩余 Major；B1、M1、M2 均闭环**；余 1 非阻断 Minor（未来时收据措辞与守卫盲点，已改为完成态实据，工具模式不再追加）与 Nits。收尾文档提交后 `doc_guard` 11文件0命中、`ci_local --layer docs`/`release_check --strict`（clean HEAD，含便携 zip）在本机实跑通过；此前 C4 final gate（`70db64a`）678/361.92s、C2 final（`94b282e`）673/351.74s、C1 final（`b28ad24`）658/438.28s、B final（`c639601`）648/385.76s 保持历史有效。发布状态始终 **未发布**。

## 10. Post-D 加固与长稳复验（m117；不发布）

> 2026-12-20 04:16 起；基线 `a93cd68`（Phase D 最终收据）。只做工具加固/长稳复验/便携重建；不改产品 UI 像素/固件/引擎/基线；未发布/未上传/未签名。

- **`tools/ui_soak.py` 加固**：`bounds`（GetWindowRect，含不可见 resize border）与 `visible_bounds`（DWM ExtendedFrameBounds）并记；`bounds_stable`/`all_bounds_in_workarea` 以可见外框为准（另记 `all_getwindowrect_in_workarea`）；`--sim-workarea` 作为越界判据并记 `simulated_workarea`/`real_work_area`；Win32 显式原型/返回值检查；`run_ui` exit_code 必须 0；既有 out 未 `--replace` 启动前退出 2。
- **900s 四窗 auto soak（默认 2560×1392；产物为加固前旧 schema，无 visible_bounds 字段，用加固后 summarize 内存复算 PASS，未改写 JSON）PASS**：180 采样、4 窗×180、auto 180/180；WS 193.08→195.14/最高195.26MiB；Private 166.16→167.19/最高167.43MiB；CPUΔ60.61s；句柄488–494、GDI204–210；exit0。产物 `_analysis/soak_v35/ui_soak_900.*`。
- **120s compact 125% 四窗（`--sim-workarea 1366x728 --ui-scale 1.25`）**：首轮 GetWindowRect-only 因控制窗 raw 底733>728 报 `left work area`；CUA 可见实测与 DWM 完全一致：main(165,8,1036×704) 底712、float(9,2,623×470) 底472、body(33,26,948×320) 底346、controls(57,25,718×701) 底726，**全部可见窗口在 1366×728 内**；5px 为不可见边框，不是布局回归。改用 DWM 可见外框判据重跑 **PASS**：24 采样、auto24/24、可见界全在 sim 工作区、`all_getwindowrect_in_workarea=false` 如实保留；WS 193.16→194.66/最高194.67MiB；Private 165.93→167.08/最高167.17MiB；CPUΔ7.13s；exit0。产物 `ui_soak_compact125_120.*`。
- **`tools/build_portable.py` 加固与重建**：zip 预检先于删除旧 out；PID 唯一临时名；README 许可句改为与 NOTICES 一致；license 元数据按 `--python-prefix`。当前 artifact：plan **1,883/130,609,951B**；manifest 前 **1,886 文件/130,612,174B**；含 manifest **1,887 文件/130,636,958B（≈124.58MiB）**；zip **43,053,315B（≈41.06MiB）/SHA-256 `491efc7273c3e2d8141bedf4c5f9b922b2e7fc7f9c4e9bd8c36d0c1dc382ac1b`/1,887 entries**（C4 时 e4f99069… 为历史）；verify_ok（import/--ui-info/--selfcheck 三条 rc0）；解包新目录 + 投毒 `PYTHONPATH` + `-sE` 的 `--ui-info`（sim1366+1.25→compact/1034×672/eff1.25）与 `--selfcheck` 全 rc0。
- **其它**：`doc_guard.py` 加未来时收据措辞（具体模式见 PATTERNS）模式，默认 12 文件 0 命中；`tools/real_input_probe.py` 入库（C3 仍负未验，不重试前台）；测试仍 **684**（源 def 670；C4 5+D 6；22 focused 181）；扩展 C4/D 用例覆盖 sim 工作区/覆盖保护/preflight/未来时措辞；无新增测试函数 → collect 684。
- **收据**：加固提交 `2a3759b` gate 684/359.19s（`m118_gate_v35_e_2a3759b.txt`）；修复提交 `7f5f9a2` 全量 gate **684 passed, 0 skipped, 1 warning in 358.26s**（pytest 358.8s；verify_all 18.7s；verify_lv 10.3s；consistency 0.6s；四项 **388.5s**；AV149；exit0 @04:56:35；`_analysis/m118_gate_v35_e_7f5f9a2.txt`）；文档/注记提交 `9f40621`（父 7f5f9a2；无工具/测试改动）后辅助 verify/selfcheck/demo 全 exit0；无字体 **204 passed, 5 skipped in 21.63s**（`m119_nofont_e.txt`）；clean-clone HEAD `9f40621`（04:57:40–04:58:48）：zip **10,768,969 B** / tracked **4104** / initial **4106**，collect **684（1.81s；exit0 2.2s）** / selfcheck 3.0s / focused **192（22.1s）** / fast gate **30.3s**（verify_all 19.2 / verify_lv 10.4 / consistency 0.6；四项 30.2s）/ demo 10.7s 全 exit0（`m119_clean_clone_v35_e_final.txt`）。**reviewer-v35-e 终评 Addendum-2（9f40621）：0 Blocker / 0 剩余 Major；M1、M2 均闭环**；仅余非阻断 Nit（本节收据、验收复述“不外推小时级”——本次收尾提交补写；gate 日志位于 gitignored `_analysis/*.txt` 同 m116 先例）。收尾后 clean HEAD 实跑 `doc_guard` 12 文件 0 命中、`ci_local --layer docs` 与 `release_check --strict --portable-zip <当前 zip>` 通过（见收尾验证行）。**未发布/未上传/未签名/无 tag/无 remote**；C3 真实输入仍未验、便携未在无 Python 干净机/非 Windows/未双击 bat、真实 DPI 未测、unicorn license 文本缺口、AV149 继续如实保留。

## 11. Post-RC 扩展验证（m119：full CI 实跑 + 1800s/forest 600s 长稳；m120：可选 E4-lite 读表 watch；不发布）

> 2026-12-20 05:01–05:50 本机；基线 clean HEAD `1185d08`（代码/测试同 7f5f9a2 gate）；本段无产品代码/测试改动；未发布/未上传/未签名/无 tag/无 remote。

- **`tools/ci_local.py --layer full` 实跑**（首次 full 层端到端，clean HEAD `1185d08`）：**PASS 516.3s exit0**；9 步全 rc0：doc_guard 0.05 / consistency 0.72 / doc_audit 1.62 / pytest_full 356.32 / verify_all 21.25 / verify_lv 10.29 / verify_evening 112.65 / selfcheck 2.87 / demo_fast 10.53s；summary+日志 ignored `_analysis/refs/ci_full_e_logs/`；pytest_full 双 `-q` 无摘要行但 exit0、collect=684。非远端 CI 服务；正式 gate 仍以 7f5f9a2（684 passed/358.26s）为准。
- **1800s 四窗 auto soak（origin）PASS**：360 采样、4 窗×360、alive 全程；raw GetWindowRect 全在 2560×1392 work、bounds 稳定；auto 360/360；exit0；**WS 193.05→194.95 / 最高195.16 MiB**；Private 166.03→167.52 / 最高167.76 MiB；CPUΔ109.8s；句柄487–493；GDI204–209。产物 `_analysis/soak_v35/ui_soak_1800.{json,csv,log}`（入库）。
- **600s forest 主题四窗 auto soak PASS**：120 采样、4 窗×120、raw 全在 work、bounds 稳定；auto 120/120；exit0；WS **193.45→194.96 / 最高195.51 MiB**；Private 166.65→167.52 / 最高168.17 MiB；CPUΔ35.21s；句柄487–493；GDI204–207。产物 `ui_soak_forest600.{json,csv,log}`（入库）。
- **解读/边界**：30min+10min（另前有 900s/300s/120s compact）均平台稳定，无句柄/GDI 增长或持续内存爬升；仅 `--auto` 本机/本主题/四窗，不外推小时级/多主题/真实菜单交互/真实 DPI；真实点击 C3 仍未验。详见 `_analysis/m119_post_rc_extended_validation.md`。
- **可选 E4-lite（m120；只读动态 watch）**：服务表 `0x40A09008..0x40A0AA48`（120×56）；P-cold 自然3,539,094 条：读 **4,355**（12 个地址仅落 4 个真登记槽 0-based7/8/16/39=1-based8/9/17/40；从未读116空槽）、写 **1,256**（与 m107 L2 一致）；P-resume +10M 条：**读0写0**；`ASSET_UNCHANGED=True`。静态字面量 0 处（与 m107 E17 一致）；本结果不改变 Phase A 全负/止损/不可解锁口径，不声称完整静态读者映射。脚本/输出 `_analysis/phase_a/e4_service_table_reads.py`、`e4_output.txt`；报告 `_analysis/m120_e4_service_table_reads.md`。
- **3600s（1 小时）四窗 auto soak（origin）PASS（m121）**：720 采样、4 窗×720、raw/可见均全在 work、bounds 稳定；auto 720/720；exit0；**WS 197.00→197.87 / 最高198.48 MiB**；Private 167.91→168.11 / 最高168.77 MiB；CPUΔ217.73s；GDI204–210；句柄初始639→628→…→540（min539/max639，回落平台非增长）；产物 `_analysis/soak_v35/ui_soak_3600.{json,csv,log}`（入库）。仅本机/默认工作区/当天 origin/`--auto`；不将跨轮绝对基线直接合并、不外推更长时间/其他主题/真实交互。报告 `_analysis/m121_post_rc_final_soak_c3_retry.md`。
- **C3 真实输入再次尝试（m121；仍未能验证系统鼠标）**：自建可见探针 `tools/real_input_probe.py`（stub 宿主 UI）；CUA capabilities `sessionLocked=false`/`systemInput=true`；`activate` 后只读 Win32 `GetForegroundWindow` 实测探针 hwnd 6686986 pid4108 class TkTopLevel 已到前台（此前 FOREGROUND_DENIED 不同）；截图正常；`pwin.click([612,465])` 窗口定向模拟点击返回 dispatched=true 但 `handle_key` 无 INPUT；一次 `useSystemInput:true` 点击等待审批/交接 **30s 超时未执行**（日志无 INPUT）；未重试、未自写 SendInput、未绕过；90s watchdog 自动关闭无残留。**C3 真实输入仍未验，宿主演示口径不变**；后续需用户批准系统输入/交接或手动点击后读 `tools/real_input_probe.py` 日志。日志 `_analysis/m121_c3_retry.log`。
- **compact125 四窗 1800s soak（m122）PASS**：`--sim-workarea 1366x728 --ui-scale 1.25 --panels --auto` 30min（06:54:38–07:24:42）；360 采样/4窗×360/auto360/360；DWM 可见外框全在 sim 1366×728（main visible[165,8,1036×704]/float[9,2,623×470]/body[33,26,948×320]/controls[57,25,718×701]；稳定）；`all_getwindowrect_in_workarea=false` 如实保留（raw controls 底733>728 仅不可见边框）；WS 193.17→194.96/最高195.00MiB；Private 165.95→167.21/最高167.32MiB；CPUΔ107.86s；句柄487–493；GDI206–209；exit0；产物 `ui_soak_compact125_1800.*`；报告 `_analysis/m122_compact125_1800_soak.md`。仅模拟工作区/`--auto`/单一缩放，不外推真机/真实交互/真实 DPI。
- **状态**：测试保持 **684**（源 def 670；collect684）；本收尾提交后 clean HEAD 实跑 `doc_guard`（12 文件 0 命中）、`ci_local --layer docs`、`release_check --strict --portable-zip <当前 zip>` 复核通过（见收尾验证行）；未发布/未上传/未签名/无 tag/无 remote。
