# PENTAX K-3 II 固件模拟器 · 自主长程计划 v24.0（2026-12-19 · 02:25 → 11:30 · 对标 GFX 的窗口显示功能）

> 触发：用户 2026-12-19 01:33 反馈（独立前/后拨轮 + 更多可调参数 + 参考 GFX 完成程度做长程规划）→ 02:23 本机新指令：**『根据方案继续推进…自己生成新的目标…当前的阶段性目标是要实现对标GFX的窗口显示功能单独功能，暂时不需要实现更复杂的例如图片后处理等流程…准确获取本机当前时间，在11:30之前自主推进，任务一直持续到11:30，到达指定时间之后再收尾总结，不要在11:30之前自动停止…鼓励拆分任务并使用智能体协同』**。
> 本机时间（本文件起笔时 `Get-Date`）：**2026-12-19 02:25 +08:00**；硬截止 **2026-12-19 11:30:00 +08:00**（之后才允许收尾/标记 goal complete）。
> goal：`goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`（rev 3，active/armed；objective 已改为 v23 收口 + v24+ 窗口显示至 11:30）。
> 前序：v23.0 工作树未提交（HEAD `8abbe25` = v22.0；541 tests → 552；见 [计划 v23.0](PENTAX-K3II-自主长程计划-v23.0-2026-12-19.md)、`_analysis/m78–m82`）。
> 参照：`_analysis/m78_gfx_controls_census.md`（GFX100S v0.3.0 快照实测）；`gfx100s-emulator-main/docs/manual/USER_MANUAL.md` §1–§3。

## 0. 一句话

先完成并提交 **v23.0**（独立虚拟前/后拨轮 + 16 项/5 组参数 + E-Dial 模式默认表）；随后把工作重心切到**GFX 对标的窗口显示功能**：把当前『一个 Tk 窗口里全塞满』升级成**控制中心 + 可独立开合/置顶的显示与控制面板**（浮动屏幕/EVF 镜像窗、机身窗、Controls 键位/快捷键窗、界面配色/主题、模式拨盘/对焦拨杆等），每项单独可开关、可单测、有截图与诚实边界；**不做**图像后处理、RAW/JPEG 编解码、镜头/Vulkan 光学、音频等复杂流程。持续到本机 11:30，不早停。

## 1. 用户要什么（逐句落到判据）

| 用户原话 | 本轮落地 |
|---|---|
| 『根据方案继续推进…自己生成新的目标』 | 接管 v23 未完成收口；本文 v24.0 为新阶段计划，goal 已 edit/resume（rev 3）。 |
| 『实现对标GFX的窗口显示功能单独功能』 | 以 GFX 的窗口/显示架构为参照（Control Center、独立浮动窗口、六面/三面机身窗、Floating EVF + Pin、Controls 对话框、主题/配色切换），逐项做成**独立可开关的宿主窗口功能**（v24–v26）。 |
| 『暂时不需要实现更复杂的例如图片后处理等流程』 | 明确不做：RAW/JPEG 解码/编码、真实成像、镜头/光学/Vulkan、音频、Web 服务/HTTP API、多语言、游戏手柄原生层。屏幕仍是宿主 PIL 近似/占位。 |
| 『准确获取本机当前时间，在11:30之前自主推进…到达指定时间之后再收尾…不要在11:30之前自动停止』 | 每轮/每里程碑用 `Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'` 取本机时钟；< 11:30 只推进不收尾、不 complete；≥11:30 才做最终验收/收口/总结/update_goal complete。 |
| 『遇到问题与困难…分析总结、检查是否出错、规划接下来的方向与进度，再继续』 | 失败/阻断写入 `_analysis/m8x` 或推进记录；先诊断（日志/hash/最小复现），重规划里程碑；不空转、不重复盲试；必要时降级/换实现。 |
| 『鼓励拆分任务并使用智能体协同』 | 里程碑拆给子代理（研究/设计/独立模块/只读复核）；lead 统一整合 app.py/realscreen.py 等共享文件、跑门禁、收口。并行有独立范围与写域。 |

## 2. 当前基线（02:25 实测）

- 仓库 `F:/gfx100s-emulator/pentax`；HEAD `8abbe25`（v22.0 收口）；工作树 dirty（v23.0 未提交）；Python 旧窗已不在（用户/会话重置后无 python 进程）。
- v23.0 工作树：`k3ii/ui/hostparams.py`（16 项/5 组）、`k3ii/ui/hostdials.py`（新，纯逻辑 + 模式默认表）、`k3ii/ui/realscreen.py`（动态读取/注记/模式自动）、`k3ii/ui/app.py`（双拨轮 Tk + Notebook 5 组 + 帮助）、`run_ui.py`、测试 `test_ui_hostparams.py`（8）、`test_ui_hostdials.py`（8）、`test_ui_realscreen.py`（31，AST allowlist 加 hostdials）；collect **552**（源 def 538）；focused 47 passed；无字体 42 passed/5 skipped；隐藏 Tk smoke 通过；外部真实交互已把窗口拨轮改为 1/250、F8.0 并切 Live View（`_analysis/frame_realscreen.png` sha `63481afa…` = `render_liveview({'shutter':'1/250','aperture':'F8.0'})`）。
- 已有文档：计划 v23.0（已含 census 校正）、m78 census（43 KB）、m79–m82 报告、用户交互截图、v23 status/liveview 参数图；**尚缺**：v23 入口/收口/推进记录、审计摘要/README 顶部 v23、全量 gate 日志与 verify 等（当前后台 job 正在跑全量 gate → `_analysis/m83_gate_full_552.txt`）。
- 已知 GFX 窗口事实（详见 census）：Control Center + 可移动机身窗口；顶部 header（Load/Pause/Flash/Lens/Controls/Body/UI/Reload/Lang）；六面 body 可单独开关 + Arrange Windows；Floating EVF 独立窗口 + Pin 置顶 + F6/F7/F8；Controls 对话框 36 actions + 键盘/手柄；4 body themes / 5 UI themes / 6 语言。**我们只借窗口/显示/交互架构，不借重资产与固件消费。**

## 3. 时间盒与阶段（每阶段结束提交/可回滚；随时用 Get-Date 校正）

| 阶段 | 时间窗（本机，目标） | 主题 | 核心交付（DoD 摘要） |
|---|---|---|---|
| **P0 v23.0 收口** | 02:25–03:05 | 独立双拨轮 + 16 参数（已编码） | 全量 gate 552 绿+日志；verify_evening；selfcheck/demo；doc audit/consistency；复核发现处理；v23 入口/收口/记录/README/审计摘要；最新截图；clean-clone；提交；树 clean。 |
| **P1 v24.0** | 03:05–04:45 | 窗口架构：控制中心 + 独立浮动显示窗 | ① `TkApp` 支持 **可开合独立 Toplevel 面板**的公共机制（open/close/show、同步刷新、关闭不退出、主窗关闭清理）；② **浮动屏幕/EVF 窗**（镜像当前屏幕，1×/2×，**Pin 置顶**，跟随换页/调参刷新，独立标题/caption）；③ **机身窗**（可复用的 3 面机体画布 + 屏幕/肩屏镜像 + 主题切换，独立 Toplevel/可选）；④ 主窗 header 工具栏加入面板开关（文字/状态反馈）+ `--float`/`--body-window` 或类似 CLI（默认不自动开，保持旧行为/测试）；⑤ 纯逻辑模块 + 单测（不依赖真屏）+ 隐藏 Tk smoke；⑥ 文档/截图/报告/提交。 |
| **P2 v25.0** | 04:45–06:45 | 控件中心与窗口显示广度 | ① **Controls / 快捷键窗**（独立 Toplevel）：显示/编辑键位映射（纯 Python `keybindings` 模型 + Tk 捕获/恢复默认），可触发拨轮/参数/窗口/页面动作；② **模式拨盘控件**（独立轮盘/扇形选择，改 exposure_mode 自动套 E-Dial 默认）与/或 **对焦拨杆（AF.S/AF.C/MF）** 独立控件；③ **界面配色主题**（至少 3 套 palette：dark/light/brass 等，切换主窗/新窗配色，尽量可逆）；④ 测/截图/文档/提交。可按时间删减，但每项要真能用/有边界。 |
| **P3 v26.0** | 06:45–09:15 | 全部显示联动 + 体验打磨 | ① Control Panel A/LV/C 接入宿主参数（14/16 项能反映的字段随动；默认 hash 不变）；② EV 条/指针/ISO 标签等 HUD 随 ev 等联动（可选）；③ 浮动窗/机身窗与主窗状态完全同步（最新帧/肩屏/模式/主题/拨轮目标）；④ 主题/快捷键与窗口布局的持久化（如时间允许）；⑤ 帮助/README/截图更新；⑥ 如出现回归，先修后继续。 |
| **P4 v27.0** | 09:15–10:45 | 证据加固/复核/清理 | 既有 552+ 新测全绿；独立复核（子代理）；全量 gate/verify/doc audit/consistency；3×运行或长稳（可选，不假装）；clean-clone；文档链一致；整理未做项。 |
| **P5 终局** | 10:45–11:30 | 终检与收口（不早于 11:30 complete） | 10:45 起做终检/收口文档/提交；**11:30 到点后**做最终时间戳检查、终检汇总、给用户中文总结并 `update_goal complete`。若 11:30 前已全部完成，仍保留 goal active 做低风险增强/证据补强/等待到点，不提前停。 |

> 时间为计划目标，不晚于 11:30 硬截止收尾；若某阶段超时，就砍其非核心项、保 v24 的核心窗口机制和回归，然后继续推进下一阶段（记录未做）。

## 4. 里程碑/DoD 细化（v24.0 先做）

### M84 — 窗口管理公共层（纯逻辑 + Tk 接线）
- 新 `k3ii/ui/window_layout.py`（纯 Python，不 import Tk）：窗口标识（`float`, `body`, `controls`, ...）、默认几何（相对主窗/主屏的偏移）、可见状态、pin/topmost 状态、缩放（monitor scale 1×/2×）、打开/关闭/切换/整理（arrange）纯逻辑；常量 `WINDOWS`/`DEFAULT_STATE`；`WindowLayout` 类（`toggle`, `open`, `close`, `set_pin`, `cycle_scale`, `arrange`, `rows`）；无 Tk 可单测。
- `TkApp`：`self._panels={}` + `_panel_open/_panel_close/_panel_toggle`；主窗 `WM_DELETE_WINDOW` 关闭时销毁子窗；主窗工具栏加 `浮动屏幕`、`机身窗`（可选 `控制窗` 后续）；状态栏反馈；不改变默认启动自动开合（保持既有测试/默认截图像素/窗口尺寸不变——按钮允许加高工具栏/窗口高度，注意 v23 截图尺寸变化如实记）。
- 新测试 `tests/test_ui_window_layout.py`（纯逻辑）；`tests/test_ui_panels.py`（Tk 接线/隐藏 Tk smoke 可在测试脚本中或测试内用 withdraw；若环境无显示则跳过？Windows 有）。
- DoD：`WindowLayout` 可切换/排列；主窗能用按钮开/关/重开浮动窗与机身窗；浮动窗内容随主窗 `capture` 更新；pin 生效（`-topmost`）；关闭/重开无异常；既有 552 tests 全绿；报告 `_analysis/m84_window_manager.md`；提交。

### M85 — 浮动屏幕/EVF 窗（Floating Monitor）
- 独立 `tk.Toplevel`（标题 `K-3 II · 浮动屏幕（宿主镜像）`），初始几何相对主窗；画布显示当前屏，可选 `1×`/`2×`（2× 用 PIL nearest 由原帧放大，不虚构细节；居中/背景主题色）；底部 caption 行 + 控制按钮：`置顶 Pin`（Toplevel `-topmost` on/off，状态可见）、`缩放 1×/2×`、`抓一帧`（调用 app.capture）、`关闭`（仅隐窗，不销毁？或销毁并可重开）。
- 跟随：`_on_capture` 后刷新浮动窗图像 + caption + help? （caption 按 page 变）；拨轮改值触发 capture → 自动跟随。独立窗口不拦截/抢主窗焦点（在后台更新）。
- CLI：`--float-monitor` 启动后自动打开（可选，默认关；`run_ui` help 写明）；`--float-pin` 可置顶初始；保留 `--screenshot` 行为（只截主窗）。
- 测试：纯逻辑 `window_layout`；Tk 隐藏 smoke 开/关/更新；若可，CUA 截图为证（不能则如实）；报告 `m85_float_monitor.md`。

### M86 — 机身窗（Body Window，可复用三面机体）
- 重构成可复用 `BodyPanel`（或 `k3ii/ui/body_window.py`）：使用现成 `body.compose_parts`/`body_canvas.draw_body`/`body.hit_parts`/`dial_marks`/`rotate_marks` 画 front/back/top 三面矢量；**屏幕镜像**（back.lcd + back.eyecup 缩略）用当前帧；**肩屏**用 `panel.shoulder_lines(state, ...)`（来自 session.state，复用 `TkApp._on_state` 的数据或 BodyPanel 自取）；支持主题 dark/studio 切换；按键点击映射 `keymap.key_for_body_part` → `app._press_key`；按下反馈。
- 独立 Toplevel `机身窗（宿主示意）`；主窗工具栏 `机身窗` 按钮；关闭可重开；`--body-window`/`--body-theme` 可选。与 `--realscreen` 默认无 body 不冲突；原 `--body`/`--camera` 行为不变。
- 限制写明：三面（非 GFX 六面）、矢量示意非照片贴图、不是真机按键矩阵；仍为宿主演示。
- 测试：纯几何已有 `test_ui_body.py`；新增 `test_ui_body_window.py`（可隐藏 Tk smoke）；报告 `m86_body_window.md`。

### v25.0（详见后续补充，保持在此文件夹档）
- Controls 窗 + 快捷键模型 `k3ii/ui/keybindings.py`：默认键位（如 `[`/`]` 前后拨轮、`-`/`=`? `F2` 打开浮窗、`F3` 机身窗、`F4` 控制窗、`Tab` 切参数组? 不抢 Tk 默认；用 ctrl/alt 组合避免输入框冲突）。映射到 `TkApp` 行为：`turn_dial:dial:delta`、`cycle_target:dial:step`、`reset_param`、`toggle_window`、`capture` 等。Controls Toplevel 显示动作/当前键位/说明，允许选中行按新键重绑（保存到 `_analysis`? 或用户目录 `%APPDATA%`? 必须写 workspace 内若要求；可用 `k3ii_ui_bindings.json` 在仓库根/或 in-memory + 重置。谨慎不污染 git；置 `.gitignore`? 或只内存 + 显示“本次会话”；持久化可选）。
- 模式拨盘：独立 Tk 控件/在 Controls 窗；画 8 档旋转；点击/滚轮/拖动改 exposure_mode；自动 E-Dial 默认；状态反馈。
- 配色主题：`k3ii/ui/palette.py` 纯逻辑 token（bg/panel/fg/accent/dim/edge...）至少 3 套；主窗控件重着色（需要遍历 widgets 或统一 style 注册）；先做浮动窗/机身窗 + 主窗背景/标签/按钮；若太费时降级为 window-level palette 并如实记。

### v26.0（后续补充）
- Control Panel 三变体动态化（`render_panel(..., values=None)`）：从 16 项中选取已在面板显示的文字字段（例如曝光模式、ISO AUTO、文件格式、JPEG 像素/质量、白平衡?）替换默认示例；默认 bytes 不变；测试逐项；若与 m76 固定版式冲突，保留默认结构、仅换文字值。
- EV 条/EV 值随 `ev` 移动的视觉联动（默认不动）；AF 对焦方式/白平衡等额外字段已由 v23 覆盖。
- 若时间有剩：帮助/工具提示/事件日志窗/窗口布局记忆/小优化。

## 5. 边界（全程不变）

1. **宿主演示，不冒充固件**：所有屏幕/参数/拨轮/窗口均是宿主 Tk/PIL 示意；不是固件像素、不是机内状态、不写入检查点/镜像/引擎；不重开已结案逆向。
2. **不做图像后处理/成像/RAW/JPEG 编码/镜头/光学/音频/HTTP 服务/多语言/游戏手柄原生层**（用户明确暂时不需要复杂流程）。Playback 仍是占位与手册示意。
3. **既有默认渲染逐字节不变**：任何新参数/新绘制只在 changed/shown 时出现；默认 hash/测试保留。
4. **测试不回归**：v23 后 552 tests 全绿；新功能加测试；跳过/未验证如实写；不以“测试通过”替代真实窗口证据，也不以截图替代自动测试。
5. **用户交互优先**：如果用户正在用窗口，不用系统输入抢；可以读取截图。需要重启/关闭自己启动的窗口时先确认无用户交互；外部交互截图入证据。
6. **时间**：所有阶段判断用本机 `Get-Date`（Asia/Shanghai）；日志写实际时刻；**11:30 前不 complete 不 final 收尾**。

## 6. 每阶段收口清单（Definition of Done）

- 代码/测试改动 + 报告 `_analysis/m8x_*.md` + 截图（若 UI）。
- focused tests 绿 + 无字体（UI 相关）通过；必要时全量 gate（若改公共模块/引擎外 UI 影响面大）。
- `consistency_check` / `m41_doc_audit` 若涉及数字/入口/README 则跑；doc audit 目标仍 162/162/0。
- 更新推进记录/入口/README/收口文档；提交小步（每里程碑至少一提交）；树 clean；删 `debug.log`；无残留 python（除非留给用户的窗口，需标注）。
- 未做/风险写入收口/推进记录；下一步计划更新到本文或新计划。

## 7. 风险与应对

| 风险 | 应对 |
|---|---|
| Tk 多窗口在无用户会话/隐藏时行为不同 | 隐藏 Tk smoke（withdraw 根/子窗）做无显示测试；真实截图为辅；失败则降级单窗实现并记录 |
| Toplevel 销毁后引用/回调异常 | 关闭只 withdraw/hide 不 destroy（重开复用），或 destroy 后清空 registry；主窗 close 时统一销毁；隐藏 smoke 覆盖开/关/重开 |
| 新增按钮/工具栏使窗口超 1440 高或宽度溢出 | 计算/实测 CUA 截图；过宽时缩字号/换行/分组；2560×1440 屏幕可用 |
| 控件过多导致代码膨胀、测试慢 | 每个窗口一模块/纯逻辑分离；不把渲染逻辑写进 Tk；测试纯逻辑 + 少量接线 |
| 主题重着色破坏旧界面/测试 | 默认 palette 保持当前视觉/尺寸；新主题只换色不换布局；默认 hash/截图校验；做不完降级 |
| 快捷键与 Tk/系统冲突 | 用 Ctrl/Alt 组合 + F 键；`<KeyPress>` 只在主窗 focus 时响应；不拦截 Text 输入（本应用无文本输入）；Controls 窗可恢复默认 |
| 时间失控/过早收尾 | 每轮先 `Get-Date`；计划表对照；晚于计划则砍非核心；**<11:30 不 complete**；留 45 min 终局缓冲（10:45 起收口文档，11:30 后最终 complete） |
| 上下文压缩/会话重置 | 关键状态写 `docs/PENTAX-K3II-自主推进-v24.0-2026-12-19.md` 与 `_analysis/m8x`；每阶段提交；新会话先读入口/记录/计划 |

## 8. 参考文件

- `_analysis/m78_gfx_controls_census.md`（GFX 控件/窗口/输入 completion 实测）。
- `gfx100s-emulator-main/docs/manual/USER_MANUAL.md` §1（Control Center/六面/Floating EVF/主题/Controls）。
- `k3ii/ui/body.py`、`body_canvas.py`、`panel.py`（已有三面机体/肩屏几何）；`k3ii/ui/app.py`（当前 TkApp）；`k3ii/ui/hostparams.py`/`hostdials.py`/`realscreen.py`（v23 成果）。
- `docs/PENTAX-K3II-自主长程计划-v23.0-2026-12-19.md`、`m79–m82` 报告、v23 入口/收口（P0 后生成）。

## 9. 执行记录（动态追加；以本机 Get-Date 为准）

- 02:23–02:25 会话恢复：核对本机时间 02:23:05；工作树为 v23 未提交；旧窗已关闭；goal edit→rev2 后 resume→rev3（armed）；启动全量 gate（后台 job `pwsh-824d5734e2c541df`，日志 `_analysis/m83_gate_full_552.txt`）；recruiter reviewer-v23 复核。
- 02:24–02:50 **v23.0 收口完成**：复核 `reviewer-v23` 无 Blocker（M1/m1/m2/m3 修复+回归）；554 tests 终检 **554 passed / 384.70 s / 四项 417.4 s / AV 148**；verify_evening exit0 全过；selfcheck/demo exit0；clean-clone 3906=3904+2（collect 554/focused 64/fast 33.0s）；提交代码 `aeb9b14` + clean-clone 报告 `21776c3`（详细：[收口 v23.0](PENTAX-K3II-收口-v23.0-2026-12-19.md)）。
- 02:50–03:03 **v24.0 M84–M86**：`window_layout.py`（WindowLayout/arrange_positions/overlapping_pairs）+ `panels.py`（FloatMonitorPanel/BodyPanel）+ app 面板管理/防抖跟随/close 销毁 + 工具栏按钮/`--float-monitor`/`--body-window`；修复首次外框重叠（+12×40 余量）实测三窗无叠（main 918×1199 @59,52；float 515×440 @995,83；body 658×312 @995,543）；测试 +18（window_layout 9 + panels 9）→ collect **572**（源 def 558）；隐藏 Tk smoke `.invoke()` 通过；截图 `docs/images/k3ii-v24-*.png`（3 张）。
- 03:06:25–03:13:27 **v24.0 全量 gate**：**572 passed, 0 skipped, 1 warning in 386.54 s**（pytest 387.2 / verify_all 21.8 / verify_lv 11.6 / consistency 0.7）；四项 **421.3 s**；**AV 148**；exit 0（`_analysis/m84_gate_full_572.txt`）。
- 03:13–03:1x v24.0 收口（verify_evening/selfcheck/demo/clean-clone/提交）；随后恢复 v25.0 WIP（Controls 窗/键盘快捷键/模式拨盘/对焦杆）。
- 03:19–03:31 **v25.0**：控制窗（ControlsPanel，452×658：8 模式拨盘点击/滚轮/◀▶ 环绕 + E-Dial 默认表、AF.S/AF.C/MF 3 按钮、快捷操作、快捷键提示/边界）+ `keybindings.py` 9 动作（F5–F8 / `[ ]` / `, .` / Ctrl+R；root+面板 Toplevel 焦点；不向固件发键）+ 参数直设 API（HostParams.set_value→set_host_param→`_set_param_value`）；help 快捷键行；`--controls-window`；工具栏三按钮（主窗 971×1233）。排布实测修正 size_hint req+2×32、app gap=8 margin=4 → 四窗 CUA 无重叠（main (33,26,971,1233)、float (1018,10,515,440)、body (1018,458,658,312)、controls (1018,778,452,658)；bottom1436）。测试 +13→**585**（源 def 571）；focused 95、无字体 90+5；全量 **585 passed / 457.51 s / 四项 496.3 s / AV 148**（`m87_gate_full_585.txt`）；报告 `m87_m89_v25_controls_shortcuts.md`、入口/收口 v25.0、截图 `docs/images/k3ii-v25-*.png`。
- 03:43–03:57 收口 v25.0：提交代码 `6378556` + clean-clone 文档 `4735e7d`；干净重跑全量 gate exit0（**585 passed / 554.04 s（pytest 554.9）/ 四项 604.1 s / AV 148**，`m87_gate_full_585b.txt`）；verify_evening/selfcheck/demo exit0；clean-clone 3932=3930+2、collect585、focused95、fast48.4 s、demo exit0；报告 `m87_m89_v25_controls_shortcuts.md`、`m87_clean_clone_v25_final.md`、入口/收口 v25.0。
- 03:57–04:0x **v26.0 M90–M92**：`ui_theme.py`（23 token × 4 套 origin/daylight/nordic/midnight + 旧→新映射 + Tk 树/Canvas 重着色 + clam ttk 样式）；app `--ui-theme`、`_c`、`cycle_ui_theme`（F9/Controls 按钮）、`arrange_windows`（工具栏/Controls/F10）、`arrange_panels` gap→≥3/margin→≥2 自适应；ControlsPanel `_c` 全量/配色+整理按钮/`compact_hint`（11 项完整表保留）；body 画布 `_ui_theme_skip`；8 张主题截图；测试 585→**593**（源 def 579；ui_theme 3 + theme_app 3 + panels 自适应 2），focused 103、无字体 98+5；隐藏 smoke `v26_theme_smoke.py` 过；真窗 origin/daylight/midnight 四窗 CUA 无叠（main 1036×1240；float/body/controls x=main右侧+14，columns y=10/458/778，bottom1436）；报告 `m90_m92_v26_ui_theme.md`、入口/收口 v26.0。
- 04:14–04:19 **v26.0 收口**：全量 gate **593 passed / 521.78 s（pytest 522.6）/ 四项 558.5 s / AV 148 / wrapper exit 0**（`m90_gate_full_593.txt`）；verify_evening/selfcheck/demo exit0；提交 `1cff3b7`；clean-clone zip 8,201,886 B、**3947=tracked3945+2**、collect593/selfcheck OK/focused103(5.9s)/fast38.1s/demo exit0；文档 `1cff3b7`/`f6c3314`。
- 04:18–04:2x **v27.0**：Control Panel 宿主联动（changed-only）：`HostParams.PANEL_HOST_KEYS/panel_overrides`；`render_panel/LV/C(values=None)` 覆盖 A #16 focus/#19 format/#9 filter、LV #19/#9、C #23 exposure_mode/#2 模式全名/#9 filter；`panel_host_fields/panel_host_caption`；RealStatusSource `_render('panel')` 传 overrides+更新 caption+info `panel_host_overrides/panel_host_fields`；新增 `test_ui_panel_hostsync.py` 3 → collect **596**（源 def 582），focused 106、无字体 101+5；4 张动态 PNG（`k3ii-v27-panel-*.png`）+ 隐藏 smoke 通过；默认 A/LV/C hash/金标不变；报告 `m93_v27_panel_hostsync.md`、入口/收口 v27.0；gate/clean 下续。
- 04:29–04:34 **v27.0 收口**：全量 gate **596 passed / 410.37 s（pytest 411.2）/ 四项 447.3 s / AV 148 / wrapper exit 0**（`m93_gate_full_596.txt`）；verify/selfcheck/demo exit0；提交 `5d9cbcc`；clean-clone zip 8,291,249 B、初始 **3956=tracked3954+2**、collect596/selfcheck OK/focused106(6.4 s)/fast40.0 s/demo exit0；clean 文档 `c563f8b`。
- 04:33–04:4x **v28.0**：`ui_prefs.py`（PREFS_VERSION=1；default/sanitize/prefs_to_layout_kwargs/load/save 原子；ui_theme/body_theme/panels open/float pinned+scale）；TkApp `ui_prefs_path` 启动加载（prefs 优先于 CLI theme）→WindowLayout→初始主题后恢复 open 面板→350ms 重排；`ui_prefs_snapshot/_save_ui_prefs`；保存触发 open/close、cycle_ui_theme、close()、float Pin/scale、body theme（同步 app.body_theme）；`run_ui --prefs-file`；+7 tests（prefs 4 + prefs_app 3）→ collect **603**（源 def 589），focused 113、无字体 108+5；隐藏 Tk smoke 保存→重启恢复（daylight/studio/三面板/Pin/2×/960×640/body studio）+ 坏 JSON 回退；真窗只传 `--prefs-file` 恢复四窗（main 1036×1240、float/body/controls @x1265 y10/458/778；daylight+studio），截图 3 张 `k3ii-v28-prefs-restored-*.png`；报告 `m94_m95_v28_ui_prefs.md`、入口/收口 v28.0；gate/clean 下续。
- 04:37:17–04:44:44 **v28.0 全量 gate**：**603 passed / 410.33 s（pytest 411.2）/ 四项 447.0 s / AV 148 / wrapper exit 0**（`m94_gate_full_603.txt`）；verify/selfcheck/demo exit0；提交 `edc6b50`；clean-clone zip 8,516,750 B、初始 **3966=tracked3964+2**、collect603/selfcheck OK/focused113(6.7s)/fast36.6s/demo exit0；clean 文档 `ab41909`。
- 04:49–04:54 **v29.0 机身窗单面视图**：`body_view.py`（all/front/back/top、BODY_FACE_CANVAS 640/360/360/420×210 同高、caption/按钮/循环）；`BodyPanel.face`（body_parts+scale_parts、6px pad、按面镜像/肩屏、隐藏 hint、caption 620 wrap 保高 312）、`set_face/cycle_face/_on_face`；F11（12 行）+`--body-face`+prefs `body_face`；+4 tests → collect **607**（源 def 593），focused 117、无字体 112+5；隐藏 smoke `v29_face_smoke.py`；真窗 4 张 `k3ii-v29-body-*.png`（front 515×312、back 536×312、top 499×312、all 799×312 四窗无叠）；报告 `m96_v29_body_faces.md`、入口/收口 v29.0；gate/clean 下续。
- 04:55:17–05:02:37 **v29.0 全量 gate**：**607 passed / 404.25 s（pytest 405.1）/ 四项 440.1 s / AV 148 / wrapper exit 0**（`m96_gate_full_607.txt`）；verify/selfcheck/demo exit0；提交 `40f70bd`；clean-clone zip 8,608,263 B、初始 **3976=tracked3974+2**、collect607/selfcheck OK/focused117(7.0 s)/fast39.7 s/demo exit0；clean 文档 `6023e87`。
- 05:07–05:1x **v30.0**：`auto_arrange`（prefs 默认 True；`--no-auto-arrange`；`toggle_auto_arrange`；Configure/open 门控）；`open_all_panels/close_all_panels`（控制窗 `auto_btn`/`all_btn` 动态文案、状态栏、open/close 后 `_refresh_controls_panel`）；+4 tests（window_actions 3 + controls 1）→ collect **611**（源 def 597），focused 121、无字体 116+5；隐藏 smoke `v30_window_actions_smoke.py`；真窗 v30 四窗 origin 无叠、controls 498×658 截图 `k3ii-v30-controls-window-origin.png`；报告 `m97_v30_window_actions.md`、入口/收口 v30.0；gate/clean 下续。
- 05:10:08–05:17:37 **v30.0 全量 gate**：**611 passed / 412.06 s（pytest 412.9）/ 四项 449.0 s / AV 148 / wrapper exit 0**（`m97_gate_full_611.txt`）；verify/selfcheck/demo exit0；提交 `c713583`；clean-clone zip 8,668,958 B、初始 **3982=tracked3980+2**、collect611/selfcheck OK/focused121(5.7s)/fast31.8s/demo exit0；clean 文档 `d1ed931`。
- 05:21–05:25 **v31.0**：Control Panel #20 宿主联动：`PANEL_HOST_KEYS` 增 jpeg_pixels/jpeg_quality；A/LV #20（jpeg_pixels→文字 14M/6M/2M；jpeg_quality→BETTER/GOOD 替代星；默认 L+3星不变）；+2 tests → collect **613**（源 def 599），focused 123、无字体 118+5；3 张 `k3ii-v31-panel-*.png`；报告 `m98_v31_panel_jpeg20.md`、入口/收口 v31.0；gate/clean 下续。
- 05:23:50–05:30:31 **v31.0 全量 gate**：**613 passed / 368.68 s（pytest 369.4）/ 四项 400.6 s / AV 148 / wrapper exit 0**（`m98_gate_full_613.txt`）；verify/selfcheck/demo exit0；提交 `88d117b`；clean-clone zip 8,746,696 B、初始 **3990=tracked3988+2**、collect613/selfcheck OK/focused123(5.6s)/fast31.0s/demo exit0；clean 文档 `f07577f`。
- 05:34–05:38 **v32.0**：positions 记住窗口位置（`remember_window_positions` geometry 坐标；auto 关重启/重开恢复；控制窗 `记住窗口位置` 按钮 587×658；prefs 默认/sanitize/snapshot）；reviewer-v30 1 Major+4 Minor 修复（init after350/delayed/debounce auto 门控；Float scale/Body set_face 门控；`--no-auto-arrange` 显式优先 prefs；机身窗关 F11 存储路径；open_panel show 失败回滚）；+6 tests → collect **619**（源 def 605），focused 129、无字体 124+5；hidden smoke `v32_positions_smoke.py`；真窗 CUA positions 演示 + 控制窗 587×658 截图 `k3ii-v32-controls-remember-positions.png`；报告 `m99_v32_positions_reviewfix.md`、入口/收口 v32.0；gate/clean 下续。
- 05:38:36–05:44:53 **v32.0 全量 gate**：**619 passed / 345.73 s（pytest 346.3）/ 四项 377.0 s / AV 148 / wrapper exit 0**（`m99_gate_full_619.txt`）；verify/selfcheck/demo exit0；提交 `3c80a3d`；clean-clone zip 8,815,712 B、初始 **3996=tracked3994+2**、collect619/selfcheck OK/focused129(5.6s)/fast30.3s/demo exit0；clean 文档 `30c0b2e`；reviewer-v30 addendum 新 2 Minor（在 v33 修）。
- 05:49–05:5x **v33.0**：forest 第 5 套宿主 UI 配色（23 token；UI_THEMES 5；--ui-theme forest/F9 循环）；机身窗标题随面（BODY_FACE_TITLES/body_window_title；_build/set_face）；reviewer addendum 2 Minor 修复（无 prefs 文案/merge 旧位置）+ gating 单测 → collect **620**（源 def 606），focused 130、无字体 125+5；隐藏 smoke `v33_theme_title_smoke.py`；CUA forest main(1036×1240)+body(526×312, 标题背面) 截图 `k3ii-v33-forest-*.png`；报告 `m100_v33_forest_title.md`、入口/收口 v33.0；gate/clean 下续。
- 06:01–11:30 **v33.0 最终验收收尾**：reviewer-v33 最终复核（无 Blocker/Major/Minor；2 Nit→收尾修 F9 desc 补 forest、旧收口 doc 门禁占位清零）；全量 gate 复跑 620 passed / 346.98 s、four 377.6 s、AV148、exit0；verify/selfcheck/demo exit0；90s+300s real UI soak（forest 四窗稳定）；综合旅程 hidden smoke；final clean-clone HEAD ae065df（zip 9,134,740 B；初始 4007=tracked4005+2；collect620/selfcheck OK/focused130/fast30.4s/demo0）；HEAD 最终 3d26ef1；11:30:08 到点 final goal complete。
- 13:47–13:56 **v34.0 分析/方案**：用户报 MENU 无效 → 根因 realscreen `handle_key` 无 KEY90 分支 + 键条缺 4WU/4WD + 图例/测试锁定 no-op；提出 P1 宿主演示菜单计划；用户批准。
- 13:56–14:1x **v34.0 实现**：`hostmenu.py`（6 项 root + Image Capture Settings 4 项，3 项接 HostParams + PEF 示例）；`render_menu` 480×320 宿主 PIL 菜单页；`RealStatusSource` menu 状态/进出/caption/help/legend；键条 13 键（7+6，新增 4WU/4WD）；`_on_direct_without_fold` 准确反馈；测试 +11 → collect **631**（源 def 617），focused 141、无字体 136+5；隐藏 Tk 点击 smoke；CUA 3 图（13 键状态/main 1036×1308 四窗无叠、菜单 root、子菜单 14M）；报告 `m102_v34_menu.md`、入口/收口 v34.0；gate/clean 下续。
- （下续 v34 gate/clean）