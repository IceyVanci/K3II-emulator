# PENTAX K-3 II 固件模拟器 · 当前入口 v35.0（2026-12-20 · Phase B Menu P2 + Phase C1 诊断 + Phase C2 响应式）

> **最新入口**（优先于 [v34.0 入口](PENTAX-K3II-当前入口-v34.0-2026-12-19.md) 及更早；v35.0 长程目标见 [长期自主完善计划 v35.0](PENTAX-K3II-长期自主完善计划-v35.0-2026-12-19.md)）。
> 触发：用户 2026-12-20 00:01（本机时间）要求「根据表单自主执行长程任务，持续到 09:30 再收尾」→ 建立 goal 并按计划先做 **Phase B（Menu P2）**；随后继续 Phase C / A / D。
> 基线：`94b282e`（Phase C2 最终收据）；当前测试 **673 项**（源文件 `def test_` 659；22 UI focused 181 passed；Phase B 最终 gate 见 §2；Phase C1 修订后 gate 见 §5；Phase C2 修订后 gate 见 §6）；报告 `_analysis/m108_v35_menu_p2.md`、`_analysis/m110_v35_c1_viewport.md`、`_analysis/m111_v35_c2_responsive.md`、`_analysis/m111_review_v35_c2.md`。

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
- **边界**：只改宿主 Tk 窗口/字体/滚动/位置；不改固件/镜像/检查点/引擎/示意屏像素；`--sim-workarea`/`--ui-scale` 显式模拟并在标题/状态/JSON 标注；未验证真实 125/150% DPI 显示器；CUA 滚动尝试 FOREGROUND_REQUIRED 未重试（滚动可达由已映射隐藏 Tk 断言+可见滚动条证明）；极小屏四窗面积不足会 tile_work（覆盖主窗但面板互不叠）或 cascade（左上贴边，超大窗允许溢出）；不谎称无叠。真实 SendInput/C3 被 FOREGROUND_DENIED 拒绝，未绕过；打包与长稳/C4 未做。
- **reviewer-v35-c2（`m111_review_v35_c2.md`）**：初轮 0 Blocker / 4 Major / 6 Minor / 4 Nit；修订：M1 anchor∩work+inside 校验/外置 anchor→tile_work/cascade + 5 组测试；M2 alpha=0 映射探针断言真实 canvas/xview/yview/菜单滚动；M3 客户区 anchor 扩外框+重测 bounds；M4 三处控件绑定 `"break"`+root guard+高精度步长+单测；Minor 旧模式零影响条件化、cascade 文案、legacy 严格性、CLI 运行时审计、恢复 Tk scaling、重复 id/负 gap。addendum：M1–M4 全部闭环，0 Blocker/0 剩余 Major（见下）。
- **reviewer-v35-c2 addendum**：M1–M4 全部闭环，**0 Blocker / 0 剩余 Major**；840 组纯几何 BAD 0；余 5 条 Nit/Minor 不阻断（pack_region 重复 id 返回 None、event_generate 未跑真实滚轮—C3 前台限制、固定 chrome 高 DPI 未验、alpha=0 探针 sleep 固定、口径小项）。
- **收据（修订后）**：提交 **`94b282e`**（14 files +472/−145）；全量 gate HEAD `94b282e` @02:48:25：**673 passed, 0 skipped, 1 warning in 351.74s**（pytest 352.9s；verify_all 19.1s；verify_lv 10.2s；consistency 1.3s；四项 **383.5s**；AV149；exit0；`_analysis/m111_gate_v35_c2_final.txt`）；辅助 verify/selfcheck/demo exit0；无字体 **193 passed, 5 skipped in 16.80s**；clean-clone HEAD `94b282e`（02:49:13–02:50:23）：zip **10,520,665B** / tracked **4058** / initial **4060**，collect **673（2.24s）** / selfcheck 3.4s / focused **181（18.4s）** / fast gate **34.1s**（verify_all 20.9 / verify_lv 11.5 / consistency 1.6；四项 34.0s）/ demo 11.8s 全 exit0（`_analysis/m111_clean_clone_c2_fix_final.txt`）。初轮 `95cbde6`（670/435.67s/clean 全过）为历史。C1 Nit N6/N7 已修复；真实 OS 输入 C3 负结果见 m112，未冒充。
