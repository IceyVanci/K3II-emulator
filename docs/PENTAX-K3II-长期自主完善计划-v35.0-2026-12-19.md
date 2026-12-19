# PENTAX K-3 II 固件模拟器 · 长程自主完善计划 v35.0（2026-12-19 设计稿 · 未执行）

> **状态：仅记录，尚未执行。** 基线：`ce25737`（v34.2 收口）、collect **634**、工作树 clean。
> 触发：用户「当前项目还有哪些不足，设计一份长程自主执行完善的任务目标，但是先不执行」→「写一个 md 记录长程计划」。
> 相关：`docs/PENTAX-K3II-收口-v34.0-2026-12-19.md`（v34.1/34.2 续节）、`_analysis/m102_v34_menu.md`、`_analysis/m104_v34_1_width_freeze.md`、`_analysis/m105_v34_2_tap_regs.md`、`docs/PENTAX-K3II-缺失项总表-2026-12-05.md`。

## 0. 当前状态（v34.2 收口）

- 已完成并验证：realscreen 四屏 + Playback 组 + **宿主演示菜单 P1**（手册印刷 p.19 / PDF p.21 顶部 6 项 + `Image Capture Settings` 4 项；MENU/4WU/4WD/4WOK/4WL/4WR；键条 13 键 7+6）；主窗 `main_size=(1034,1293)`（CUA 外框 1036×1325）修复窗口宽度抖动；`Session._run_worker` 的 uc-error break + `_auto_step` 停自动兜底；`KeyPad._invoke` 保存/还原 R0–R12/LR + `_pending_irq/_irq_due/_due_irq/_wfi_resume/_cpsr_pending/_stop_reason` 修复 `--auto` 3 次 run 后 matrix 采样导致 `UC_ERR_INSN_INVALID` 的根因。
- 测试：collect **634** / 源 def **620**；focused 142；+session 159；无字体 154+5；全量 gate **634 passed / 397.38 s / 四项 432.4 s / AV 149 / exit 0**（`_analysis/m105_gate_final_634.txt`）；verify/selfcheck/demo exit 0；clean-clone（HEAD `0cfc7f9`）過。
- 性质：路线 A 全部为**宿主绘制近似版式/示例值/占位**，不是固件像素、不是真机菜单树、无法真实拍摄；不写固件/镜像/检查点/引擎（v34.2 只改 host/keypad 探针的寄存器/状态还原）。

## 1. 当前不足（按影响排序）

### 1.1 真实固件链路（最大不足）
1. **固件自然调度不可达**：稳态 60M 条内 14 个界面站点 0 命中；字节屏/取景/回放全部是宿主字节或占位，不是固件渲染。
2. **显示/UI 不能自然触发**：固件 UI 只能宿主直调（偏离路径）；真实输入 → 固件采样 → 界面重绘闭环未建立。
3. **C-Core/服务对象缺口**：事件投递者、显示服务、UI 注册器等未解；表 A 等待者 31 个匹配不到。
4. **成像/媒体不可用**：没有相机输入、镜头/后处理、拍摄存储、视频/音频；Live View 是占位 HUD，Playback 是占位图。
5. **硬件模型不完整**：定时器/中断、显示寄存器等有已知边界；uc-error 噪声仍在（v34.2 仅治本于 host 探针，不声称引擎全保真）。

### 1.2 UI 体验与宿主演示完整性（明确 backlog）
6. **菜单 P2 未完**：只做 Rec. Mode 页签 1 + `Image Capture Settings`；页签 2–4、`4WL/4WR` 切页签、其余 5 个子页、完整菜单表（PDF p.22–28）、Playback 内 MENU 均未做。
7. **界面是近似版式**：Status/Panel/LiveView/Playback 字段/图标/数值为手册示例或 HostParams 演示，不是固件状态；屏幕不可点，靠下方虚拟键。
8. **按键/快捷键不完整**：只演示 4WU/4WD/4WL/4WR/4WOK/LIVE；Q/R、专业 E-Dial 语义、快捷操作、长按/重复/组合键未做；DISP 是否等同 INFO 未证实。
9. **窗口/尺寸适配不彻底**：主窗固定 1034×1293，只验证 2560×1440 + 100%；小屏、DPI 变化、多显示器、缩放后的布局未系统验证。
10. **不能分发**：没有便携 exe/打包；必须系统 Python + `run_ui.py`；依赖 Unicorn/Pillow/Tk 与本地检查点、镜像资产。

### 1.3 工程/验证/发布
11. **性能/长稳未系统评估**：启动约 1.3 s、单拍 auto 0.01–0.04 s 是抽样；四窗/多主题/长稳覆盖率不足；AV 149 噪声未消除。
12. **真实输入验证不充分**：系统鼠标点击只有历史记录；本轮 CUA 系统输入超时，只用 Tk `event_generate`、`_on_key_click` 直调、隐藏 smoke；物理击键/长按/DPI 缩放未验证。
13. **测试以 Python 单测 + 隐藏 smoke 为主**：缺少真实窗口端到端自动回归（四窗/主题/prefs 重启/菜单全旅）；clean-clone 只跑 fast gate。
14. **文档/版本维护成本高**：入口/收口/验收/推进/审计/缺失项多份并存、历史快照多；虽有 doc audit 162/162/0 与 consistency，但每次迭代手工填数易出占位残留。
15. **无发布/CI/签名/许可证/更新机制**；仓库无 remote/tag；旧 `gfxrun` exe 不是本项目产物。

## 2. 长程任务总目标

> 从 v34.2 起持续自主推进，分阶段完成：**A. 固件自然链路可达性攻关（只读研究，时间盒）→ B. Menu P2 与界面完整化 → C. UI 体验/响应式/便携分发 → D. 工程化/发布准备**。每阶段以可复现证据收口（测试增量、全量 gate、clean-clone、真实窗口截图/smoke），不改变已结案逆向基线和默认像素 hash；所有宿主演示必须标注；未经用户另行批准不公开发布。

## 3. 分阶段计划

### Phase A（P0 · 最高价值但高风险）：解锁固件真实调度/显示链路
- **目的**：回答“稳态 14 个界面站点 0 命中的根因、缺哪些服务对象/事件投递链、host 侧能否补齐只读模拟”。
- **任务**：C-Core 服务注册/事件投递者/表 A 31 个未匹配等待者盘点；显示服务/DPU 调用链；最小“自然触发”——能否让固件自己重绘一帧；每次负结果也归档 `_analysis/m10x_*.md`。
- **DoD**：给出可证伪结论 + 至少一个可逆 experiment harness；若不可解锁，明确 blockers 与建议，不得降级成“已实现”。
- **风险与时间盒**：2–3 个自主轮次内无进展 → 转 Phase B，保留研究笔记。**不改**固件/镜像/检查点/引擎；只在 `_analysis` 独立 harness 中只读触碰，有回退路径，不写真实检查点。

### Phase B（P1 · 高确定性）：Menu P2 与 Playback/界面完整化
- **目的**：宿主演示菜单从 P1（6+4 示例）扩到 Rec. Mode 页签 1–4 可切 + 其余分类只读分区（按手册 PDF p.22–28 摘录，范围写到 legend）；根页 `4WL/4WR` 切页签；其余根页行至少 no-subpage/只读页面提示；Playback 内 MENU 的返回/退出规则；条件具备时 Playback 菜单（手册 p.16+）。
- **实现面**：`k3ii/ui/hostmenu.py` 分层状态模型扩展；`render_menu` 页签/子页渲染；`realscreen.py` caption/help/legend/info；键条不变或明确记录。
- **DoD**：新测试覆盖页签切换/状态还原/旧页面默认像素 hash 不变；旧 `--realscreen` 行为不回归；文档/入口/收口/验收同步；全量 gate 过。
- **边界**：仍是宿主演示 Menu，不声称真机菜单树；来源标注手册印刷 p.19 / PDF p.21（p.22–28 菜单表）。

### Phase C（P1）：UI 体验、响应式与便携分发
1. **窗口/DPI 响应式**：为 `main_size` 增加 DPI 感知（`tk scaling`/`winfo_screenwidth`）与 `--scale`；小屏自动降级（隐藏/折叠次要面板或滚动）并有测试/截图；保留手动可缩放。
2. **真实输入验证基座**：可重复 Win32 `SendInput`/UIA 点击 smoke（至少 MENU/4WD/4WOK 路径）；`--help`/启动诊断补全；CUA 超时场景明确 fallback 记录。
3. **便携打包评估**：PyInstaller/zip 目录发行物让 `run_ui.py --realscreen` 一键启动；内置依赖与资产检查（镜像/检查点缺失明确降级）；记录体积/许可证；不要求此次立即发布。
4. **性能/长稳**：`--auto` 30/90/300 s soak 脚本（窗口 bounds、CPU/内存、auto 不中断、菜单可操作）；AV 噪声明归因或隔离；无回归。
- **DoD**：四窗在 100%/125%/150% DPI 与小屏的截图 + smoke；packaging 文档；全量 gate 过；没有回归。

### Phase D（P2 · 工程化/发布准备，**不发布**直到另行确认）
- 自动填数/收口脚本：从 `m10x_*.txt`/git 抽 gate/clean 数字，防 `__PLACEHOLDER__` 残留；CI 分层（fast/全量）。
- 版本/变更日志、发布清单（哈希、许可证）、文档入口收敛、历史快照索引。
- 发布前 reviewer 独立复核 + clean-clone 复验；最终 release candidate 只做证据，不公开分发。

## 4. 执行约束

- 基线 HEAD `ce25737`、634 tests、clean。
- 先不发布；任何“宿主演示”值不得冒充固件/真机状态。
- 不修改已结案逆向基线/默认像素 hash；固件/镜像/检查点/引擎只在 Phase A 独立 `_analysis` 实验只读触碰，需回退路径；不得写入真实检查点。
- 每轮产出：代码 + 测试（collect 增长）、`_analysis/m10x_*.md` 报告、收口/入口/验收/推进四文档增量、focused + 无字体 + 全量 gate + clean-clone；需要独立复核（reviewer-v30）并闭环 findings。
- 停止/重启条件：每 Phase 结束或时间盒/阻塞即总结并决定下一步；用户可随时打断/调优先级；没有新授权不进入 Phase D 的公开 release。
- 验收总则：每个 Phase 定义 DoD + 风险 + 实测数字；目标不可达时报告负结果并调整计划，绝不虚报。

## 5. 建议启动顺序与时间盒

| 顺序 | 范围 | 建议投入 | 理由 |
|---|---|---|---|
| 1 | Phase B：Menu P2 | 1–2 个自主轮次 | 确定性高、直接回应用户已使用的 MENU |
| 2 | Phase C：响应式 + 真实输入 smoke + 打包评估 | 2–3 轮 | 可测试、可复现，解决用户可直接感知问题 |
| 3 | Phase A：自然链路攻关 | 2–3 轮时间盒 | 价值最高但高风险；有独立 harness 与负结果归档 |
| 4 | Phase D：工程化/发布准备 | 按需 | 等前三阶段稳定后；发布仍需用户明确批准 |

## 6. 授权方式（尚未执行）

- 本文件只是设计稿；**尚未启动任何执行**。
- 用户可回复「开始 Phase B」或「按此目标持续自主推进」即开始；也可调整顺序（例如先 Phase A）。
