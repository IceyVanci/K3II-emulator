# PENTAX K-3 II 固件模拟器 · 自主长程计划 v20.0（2026-12-18 · 审计整改 + 验证加固）

> 编制：2026-12-18 00:18–00:25 本机 `Get-Date`。**状态：规划已落盘，未启动执行**（规划时点原文）。
> **执行结果追记（2026-12-18 05:04 本机）**：已按 goal 于 **03:14:10** 启动；A1–A6 完成，A7 已做 m71（TkApp 接线）/m72（verify_evening 范围）/m73（Control Panel A 模式 24/28 字段）；最终终检 **533 passed, 0 skipped**（复核后 360.29 s / 391.4 s / AV 148；首检 341.43/372.2）；e64/e65/e66 soak 各 3/3；详见 [收口 v20.0](PENTAX-K3II-收口-v20.0-2026-12-18.md) 与 [自主推进-v20.0](PENTAX-K3II-自主推进-v20.0-2026-12-18.md)。
> 执行窗口：T0 = 收到「按计划开始」口令时的本机 `Get-Date`；默认 **5 小时单档**（T0 → T0+5:00），可提前；用户另给截止或目标时以用户为准（只重排时间，不换目标）。
> 基线（2026-12-18 00:18–00:20 本机实测）：HEAD **3e6fb9d**；工作树 clean；python 0；**530 tests collected**（0.17 s）；`sandbox_gate.py --fast` **31.7 s**（verify_all 20.3 / verify_lv 10.8 / consistency 0.6；pytest SKIP）；`m41_doc_audit` 162/162/0；consistency 全部一致。自 `36878c2`（v19 最终代码）到 HEAD 只改过 docs（无代码/测试改动）。
> 审计链：[审计文档-2026-12-17](PENTAX-K3II-审计文档-2026-12-17.md)（自报，23:38 快照）→ [独立审计报告-2026-12-18](PENTAX-K3II-独立审计报告-2026-12-18.md)（00:05）→ [对照复核-2026-12-18](PENTAX-K3II-独立审计报告-对照复核-2026-12-18.md)（lead，提交 3e6fb9d）。**本计划 = 这三份的汇总 + 下一轮任务书。**
> 上一轮：[收口 v19.0](PENTAX-K3II-收口-v19.0-2026-12-17.md) · [自主推进-v19.0](PENTAX-K3II-自主推进-v19.0-2026-12-17.md) · [当前入口-2026-12-17](PENTAX-K3II-当前入口-2026-12-17.md)；更早：[v18.0 长程计划](PENTAX-K3II-自主长程计划-v18.0-2026-12-17.md)。

**一句话**：**先清审计账，再加新功能**。M1 不修、审计文档不改、证据范围不说清之前，不开新屏。

---

## 0. 一页纸

| 问题 | 答案 |
|---|---|
| 现在在哪（00:20 实测） | HEAD `3e6fb9d`；clean；python 0；530 collected；`--fast` 31.7 s（verify_all + verify_lv + consistency OK，pytest SKIP）；doc audit 162/162/0 |
| 上一轮到哪 | v19.0 已收口：m59–m62（Status 26/26、Playback 组 8 屏、Detailed Still 46 + Movies 28 = 并集 50）、m64 clean-clone；测试 530；全量 529 passed, 1 skipped / 371.90 s；verify 16 OK；soak e62 被中断 0/3；v18 e60/e61 各 3/3 |
| 审计说了什么 | 硬数字、基线、sha、常量可复现；**M1 真实 caption bug**；D1 commit 30→26、D4 skip 是行为条件、D6 AV 噪声、R7 字体、C21/C20 范围、D8 旧文案、D9 措辞过满、证据强度高估 |
| 本轮要解决 | **A1 修 M1 并补回归 → A2 更正审计文档 → A3 验证/门禁硬化 → A4 Playback 实点 → A5 soak e63 → A6 独立复核+收口**；A7 是全部完成后的拉伸 |
| 怎么算完成 | A1–A6 判据全部满足或如实记未完成；全量门禁、verify、doc audit、consistency、selfcheck、demo 过；收口文档 + 提交 + 树干净 |
| 怎么防跑偏 | 每项判据可证伪；时间盒到点半成品不提交；先 P0 后 P1；不重开已结案逆向；不改独立审计报告正文 |
| 什么时候停 | T0+5:00 或用户叫停；到点即收尾（门禁 → 文档 → 提交 → 汇报），不空转 |

---

## 1. 汇总：审计后我们到底在哪

### 1.1 已交付（12-17 全天 → 12-18 00:05）

- **v18.0 早场**（m48–m56）：路线 A 四屏（Status / Control Panel 字段索引格 / selection / Live View 占位+HUD）→ 518 tests；沙箱垫片+gate；clean-clone；soak e60/e61 各 3/3；v18 收口。
- **v19.0 晚场**（m59–m64）：Status 26/26（`STATUS_LIST_ONLY=()`）、Playback 组（11 键 2 行、PLAY 宿主演示键、5 项 selection 浮层、Histogram Brightness/RGB、Standard/None、Detailed Still 46 两页、Movies 28、KEY91 宿主切换）→ **530 tests**；全量 **529 passed, 1 skipped / 371.90 s**；verify_evening 16 OK；clean-clone 通过；soak e62 用户收尾时中断 **0/3**（`_analysis/refs/soak_e62_aborted_2002/`）。
- **审计文档**（`c6e5e58`，12-17 23:43）：c6e5e58 是自报审计，23:38 快照 HEAD=1a87b45；它已明写“自报汇总，不是第三方审计”。
- **独立审计**（12-18 00:05，报告 305 行）：对自报审计 + 仓库现状的独立复核（root + 子智能体），确认硬数字多数可复现，同时发现 **M1 及 D1–D9**、多项证据强度问题；这是首份覆盖 m59–m62 的独立复审。
- **对照复核**（lead，`3e6fb9d`）：逐项复核独立报告 → 接受 M1/D1/D4/D6/R7/C21/C20/D8/D9 等核心发现；同时限定报告说过头的几处（D2 时点、D3 口径、C20“每屏大字”、AV 历史、F16 与 E49 的关系、70980 转移数）。

### 1.2 审计裁定台账（审计发现 → 裁定 → v20 处置）

| 审计发现 | 复核裁定 | v20 处置 |
|---|---|---|
| **M1** Movies Detailed → 浮层 → DISP 取消后 caption 错回 Still | **真 bug**（已复现；60/120 movie 状态错；BFS 5460 状态） | **A1** 修 + 回归 |
| D1 commit 数 30 | **原审计错**：`d37dd26^..1a87b45` = 26（含审计提交 27） | A2 |
| D3 clean-clone 口径 / D5 +22 | 3805=3803+2 是 36878c2 的；1a87b45=3807、c6e5e58=3808；v19 新增是 **+21** | A2 |
| D4 skip 归因 | **原审计错**：`test_host_fwstate.py:125` 是行为条件 skip，不是“环境跳过”；AF 写 byte5 的断言没执行 | A2/A3 |
| D6 AV 噪声 | **原审计漏报**：e60/e61 每 run 148 条、e62 run1 124 条；但旧文档早称 first-chance 噪声；F16 的 E49 是另一层 | A2/A3/A5 |
| R7 跨环境字体 | **原审计错**：缺 Windows 字体 → `test_wrap_label...` 失败（102.0>100），sha 变 `e03967db6c5e` | A2/A3 |
| C21 不碰 Cpu / C20 占位文案 | 渲染模块纯 PIL 为真；`--realscreen` 整条路径启动 EmulatorSession，4 键走矩阵采样、2 键走折叠；C20 大字只在 std/none 全显，select/bright 被盖、rgb/detail 短标签 | A2 |
| D8 旧文案 / D9 措辞过满 | 属实：`run_ui.py` 的 Detailed stub / “3.13 已损坏”、`realscreen.py:948` 等；应撤“不影响三条硬声明” | A2 |
| 证据强度（空黑名单、`fields_drawn` 常量、文本切片、verify_evening 不覆盖 v19） | 属实；不构成“造假”，但应限制“通过/已验证”的读法 | A2 措辞 + A3/拉伸 |
| 独立报告自身的过强处 | D2 时点、D3 口径、C20“每屏”、AV 历史、F16、70980 转移数 | 以 [对照复核 §3](PENTAX-K3II-独立审计报告-对照复核-2026-12-18.md) 为准；不照抄这些措辞 |

> 判例原文与数字出处见 [对照复核 §2–§4](PENTAX-K3II-独立审计报告-对照复核-2026-12-18.md)。本表只作索引。

### 1.3 截至 HEAD 3e6fb9d 仍成立、待修的事实

- M1 仍在：用 `PLAY → KEY8F → 4WR → 4WOK → KEY91 → KEY8F → KEY8F` 复现，末态 movie 画面 + Still caption（28 项/46 项矛盾）。
- 审计文档仍写 30 个提交、按环境跳过、旧 clean-clone 口径等（c6e5e58 快照未被改）。
- `pytest tests/test_host_fwstate.py -q -rs` 仍 **6 passed, 1 skipped**（skip@125）。
- `WINDIR` 无字体时 `tests/test_ui_realscreen.py` 仍 **1 failed, 24 passed**；status sha 变 `e03967db6c5e`。
- `check_all.py` 成功时仍不打印 AV 行数；`m62_gate_full` 日志只有 8 行；soak e62 仍 0/3；e60/e61 的 AV 148/run 未进审计文档。
- `run_ui.py:5,11,107,196`、`run_demo.py:5`、`realscreen.py:948` 仍有旧文案。

### 1.4 三目标不变

| 目标 | 状态 | 依据 |
|---|---|---|
| 固件运行 | ✅ 未动 | 3,539,094 / 1,247 / 37 / 0 / `Root`；镜像零补丁 sha `1B87BF35…14CFC` |
| 屏幕显示 | ◕ 路线 A 近似 | Playback/Status 等均为宿主 PIL 示意，非固件像素；M1 待修 |
| 按键映射 | ◕ 部分 | 6 直读键正名；采样 C-Core 不可达；`--realscreen` 的矩阵键走固件采样、S1/KEY91 走折叠 |

---

## 2. 方向判断：为什么先整改、不开新屏

| 候选 | 收益 | 成本/风险 | 判定 |
|---|---|---|---|
| **A1 修 M1** | 清掉唯一 **真实功能 bug**；让“功能声明”重新站住 | 低（~10 行 + 测试） | ✅ **P0** |
| **A2 更正审计文档 + 旧文案** | 消除已知事实错误；让审计员读到的数字自洽 | 低（改文档/引文） | ✅ **P0** |
| **A3 验证/门禁硬化**（skip/字体/AV 计数/AST） | 把“已知盲区”变成可看见；防回归 | 中（改测试/脚本，需跑 gate） | ✅ **P1** |
| **A4 Playback 实点** | 补 v19 缺的真实鼠标证据（audit R2） | 中（桌面依赖；失败就如实记） | ✅ **P1**（可降级） |
| **A5 soak e63（修后代码）** | 给 v20 代码稳定性证据（e62 仍 0/3） | 中（3×~6 min；要处理 AV 计数） | ✅ **P1** |
| **A6 独立复核 + 收口** | 复核 M1 修复/文档更正；终检 | 中（全量 ~7 min） | ✅ **P1** |
| **A7 拉伸：证据补强 / Control Panel 手册版式 / 新屏** | 提高证明力/观感 | 高 | ⏸ 仅在 A1–A6 完成后 |
| 重开已结案逆向（0x91/0x21、DISP↔INFO、P0/排版/采样/消费…） | 无新线索 | 高 | ❌ 不做 |

**一句话**：先修“审计能证伪的错”，再补“审计说证据不够的地方”；新功能只有在 A1–A6 完成后才谈。

---

## 3. 目标与完成判据（A1–A6）

### A1（P0，m65）— 修 M1 + 回归

- 改 `k3ii/ui/realscreen.py`：`_handle_playback_key` 的 KEY8F 取消分支从 `pb_select` 回 `pb_detail` 时按 `_pb_detail_kind` 选 caption（movie → `CAPTION_PB_DETAIL_MOVIE`，still → `CAPTION_PB_DETAIL`）；或抽出 `_caption_for_page()` 统一推导。
- 顺手：离开 Playback（PLAY 退出等）把 `_pb_detail_kind` 清回 `still`（防内部状态残留）；确认不影响与 KEY91 的交互。
- 测试 `tests/test_ui_realscreen.py`：新增 movie → 浮层 → DISP 取消 回归（`PLAY,KEY8F,4WR,4WOK,KEY91,KEY8F,KEY8F` → `caption == CAPTION_PB_DETAIL_MOVIE`、`detail_kind=movie`、`fields_drawn=28`）。可选加 BFS 不变量（5460 状态；若耗时 >5 s 则不纳入 test）。
- 测试数同步：530 → **531+**（以实际为准）；README 与当前入口第一个 `**N 项**` 同步；`consistency_check` 通过。
- 完成判据：复现脚本修复前失败/修复后通过；重点测试绿；`--fast` 三项过；报告 `_analysis/m65_m1_caption_fix.md`（修复前后输出、test 名、commit）；提交。

### A2（P0，m66）— 审计文档更正 + 过期文案

- `docs/PENTAX-K3II-审计文档-2026-12-17.md` 头加「2026-12-18 审计后更正」块，并逐项改：commit 30→26（含审计提交 27）；HEAD 区分（被审 1a87b45 / 本文提交 c6e5e58 / 追加提交 3e6fb9d）；clean-clone 标 36878c2、3807/3808 口径；skip 归因（行为条件）；m64 +22→+21；C14/C19 降“部分成立”；C20 占位大字逐屏；C21/§6-1 限定（渲染模块 vs 整条交互）；R7 无字体失败；R1 加 AV 148/124；C06/C07 范围（verify_evening 不覆盖 v19；doc audit 仅 E54）；R3 更新（已有 12-18 独立审计）；删除“不影响三条硬声明”的读法。
- 原独立审计报告不改；在审计文档中嵌 link 到 [独立审计报告](PENTAX-K3II-独立审计报告-2026-12-18.md) 与 [对照复核](PENTAX-K3II-独立审计报告-对照复核-2026-12-18.md)。
- 清旧文案：`run_ui.py:5,11,107,196`（“系统 Python 3.13 已损坏”、“Detailed stub”）；`run_demo.py:5`；`realscreen.py:948`（Movies 未画）；“真机显示”标题可改“手册示意屏（路线 A）”。
- 完成判据：`m41_doc_audit` 162/162/0 不新增未解释；`consistency_check` 一致；`grep` 无上述旧文案；报告 `_analysis/m66_audit_corrections.md`；提交。

### A3（P1，m67）— 验证/门禁硬化

- **skip**：`tests/test_host_fwstate.py::test_key_status_is_written_by_firmware_fold` 现在实际断言未跑。改法二选一（先验证再选）：用 mode 3 真正负责的 S1（资源 0x42 → byte5.bit4）断言；或保留原 test 但明确 marker + 另加 S1 断言。目标是“这条测试真的断言”。若改成 0 skip，文档的 “1 skipped” 口径须同步（例如 531 passed, 0 skipped）。
- **字体**：`WINDIR` 无字体时 width 断言改为条件跳过/按 fallback 调整；正常 Windows 字体下仍 100px 断言。验证命令：`WINDIR=<no-font> pytest tests/test_ui_realscreen.py ...` → 不 failed。
- **AV 可见**：`check_all.py` 成功时打印 / 记 `Windows fatal exception` 行数（或并存 stderr 摘要）；`sandbox_gate` 日志不变语义；soak ledger 继续计 `av_noise_lines`。顺便让报告知道全量 AV 不是“0”。
- **AST 级不碰机器**：`test_realscreen_does_not_touch_machine` 改 `ast` 检查 imports（仅 stdlib + PIL，不 import unicorn/machine）；替代字符串切片。
- 可后置（不阻塞）：`fields_drawn` 改 manifest / 逐项渲染清单；`select_implemented` 命名/说明；`grid_rects` 极端参数；`verify_evening` 范围标注。
- 完成判据：上述验证命令逐条过；`--fast`（三项 + pytest SKIP）过；报告 `_analysis/m67_evidence_hardening.md`；提交。

### A4（P1，m68）— Playback 真鼠标实点（audit R2）

- 先读 `computer-use` skill，再用 CUA/Win32（沿用 `_analysis/m51_click_probe.py` 的守卫思路：`WindowFromPoint` 是 TkChild + 前台是主窗才点）跑 `run_ui.py --realscreen`。
- 至少覆盖：PLAY 进/出、DISP 三态、Playback 内 KEY8F 开/关浮层、4WL/4WR 移高亮/翻页/切 Histogram、4WOK 确认、KEY91 切 Still/Movies（11 键中未覆盖的逐一）。
- 记录：时刻 / 键 / 点前守卫 / 结果 / 屏幕证据；**失败或桌面被占用如实记「未完成」**，不把错位点击当证据。可存新截图 `docs/images/k3ii-realscreen-*.png`。
- 完成判据：`_analysis/m68_playback_clicks.md`（成功/未完成表）+ 证据图（若得）；提交。若桌面不可用 → 记未完成，不阻塞收口。

### A5（P1，m69）— soak e63（修后代码）

- 在 A1–A3 改完后、收口前：`& $PY -u _analysis/soak/soak_pytest.py --runs 3 --out _analysis/soak/e63 --label e63-v20-final`（带 shim/TEMP 环境；后台 job；~3×6.5 min）。
- 记录：`state=finished`、`runs_completed=3`、3× exit 0 / status ok、duration、`av_noise_lines` 与 `stderr_bytes`、`source_dirty_runs=[]`、tests 数、HEAD。
- 与 e60/e61（148/run）和 e62 run1（124）对比；AV 仍在就写“仍在”，不写 0；若 3/3 不成立，保留 ledger 如实记失败。
- e62 继续留存 `_analysis/refs/soak_e62_aborted_2002/`（旧代码，不续；以 e63 为准）。
- 完成判据：e63 ledger（`_analysis/soak/e63/soak_result.json` 入 git）+ `_analysis/m69_soak_e63.md`；提交。

### A6（P1）— 独立复核 + 终检 + 收口

- 只读复核（diff-reviewer 子智能体或独立 subagent）：看 M1 修复、测试是否真的覆盖、审计文档更正是否与实际数字一致、是否有新的 overclaim。发现问题 → 回 A1/A2 修，再终检。
- 终检（全部跑，记录时点与输出）：`sandbox_gate.py` 全量（~7 min；期望 531+ passed，skip 按实际）；`verify_evening.py`（shim env；16 OK）；`consistency_check`；`m41_doc_audit`；`run_ui.py --selfcheck`；`run_demo.py --fast`；可选 clean-clone。
- 文档：新建 `docs/PENTAX-K3II-当前入口-2026-12-18.md`（含首个 `**N 项**`；或更新旧入口，但 consistency 会取日期最新）与 `docs/PENTAX-K3II-收口-v20.0-2026-12-18.md`、`docs/PENTAX-K3II-自主推进-v20.0-2026-12-18.md`；README 顶部链接；把审计报告/对照复核/本计划串联。
- 完成判据：终检全绿/如实记；树 clean；python 0；最终提交（时刻 `Get-Date` 现算）；中文汇报“修了什么/还剩什么”。

### A7（拉伸，仅在 A1–A6 完成后）

- 证据补强：逐字段覆盖/渲染清单（替代空黑名单）+ `fields_drawn` 改 manifest；全状态机 BFS 测试；pixel guard 扩展。
- 或 Control Panel 手册 A 模式真版式（v18 遗留 R4）；或其它手册屏/指标；**不重开**已结案逆向。
- 明确：时间不够就不做，记“未做”；不改变 A1–A6 的通过线。

---

## 4. 里程碑与配速（相对 T0；最坏配速，可提前，不可默默延后）

| 里程碑 | 时间窗 | 内容 | DoD |
|---|---|---|---|
| **M0** | T0–T0+0:15 | 复核 + 记录起步 | Get-Date/HEAD/clean/collect 530/`--fast`；写记录；确认 M1 可复现（只读） |
| **M65** | T0+0:15–T0+0:55 | A1 修 M1 | 回归测试绿；`--fast`；报告；提交 |
| **M66** | T0+0:55–T0+1:35 | A2 审计文档更正 + 旧文案 | audit/consistency 过；数字自洽；报告；提交 |
| **M67** | T0+1:35–T0+2:25 | A3 skip/字体/AV/AST | 三条验证命令过；`--fast`；报告；提交 |
| **M68** | T0+2:25–T0+3:05 | A4 实点 | 表 + 证据（或未完成）；提交 |
| **M69** | T0+3:05–T0+3:50 | A5 soak e63 | 3/3 ledger + 报告；提交（可后台先起） |
| **M70** | T0+3:50–T0+4:40 | A6 复核 + 终检 + 收口 | 全量/verify/selfcheck/demo；入口/收口/记录；提交 |
| **缓冲** | T0+4:40–T0+5:00 | A7 拉伸 / 超时缓冲 | 只做有余力的，不硬塞 |

**优先级（冲突时按此砍）**：A1 → A2 → A3 → A5 → A6 → A4 → A7。**若桌面/实点不可用** → A4 记未完成，直接 A5/A6。**若全量失败** → 保留失败原样，先修可修项，不写“全绿”。

---

## 5. 关键操作方法（复用已有事实）

### 5.1 常用命令（PowerShell，仓库根 `F:\gfx100s-emulator\pentax`）

```powershell
$PY = 'C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe'
& $PY -m pytest --collect-only -q -o addopts=             # 530 → 预期 531+
& $PY -u _analysis/sandbox_gate.py --fast               # verify_all/verify_lv/consistency + SKIP pytest
& $PY -u _analysis/sandbox_gate.py                      # 全量（~7 min；不要与改源码并行）
& $PY -u _analysis/verify_evening.py                     # 16 OK（需 shim env）
& $PY -u _analysis/consistency_check.py
& $PY -u _analysis/m41_doc_audit.py
& $PY -u run_ui.py --selfcheck
& $PY -u run_demo.py --fast
```

- 沙箱：`sandbox_gate.py` 已封装 shim（`_analysis/sandbox_shim`）+ 工作区 TEMP（`_analysis/refs/pytest_tmp_gate`）；`verify_evening`/soak 如带 pytest 子集也要带同环境。
- 测试数同步：consistency 取**最新日期入口** + README 的**第一个** `**N 项**`；加测试后两处都要改（用 `测试 **N 项**` 的写法，别让中间短语抢匹配）。
- 提交前 `git status --porcelain`；`run_ui --realscreen` 可能留 `debug.log`（IME 噪声）→ 删；`.pytest_cache` warning 可忽略但要在报告写。

### 5.2 M1 修复的精确证据点（当前 HEAD）

- 复现：`RealStatusSource(...); handle_key` 序列 `PLAY,KEY8F,4WR,4WOK,KEY91,KEY8F,KEY8F`。
- 修复前末态：`page=pb_detail`, `_pb_detail_kind=movie`, `info.detail_kind=movie`, `fields_drawn=28`, `fields_on_page=28`, `caption == CAPTION_PB_DETAIL`（Still）；`caption == CAPTION_PB_DETAIL_MOVIE` False。
- 修复后必须：`caption == CAPTION_PB_DETAIL_MOVIE` 且 `!= CAPTION_PB_DETAIL`；BFS 再验 60 个错 → 0（contract：除 movie detail 外无 caption mismatch）。
- 代码点：`k3ii/ui/realscreen.py` 的 `_handle_playback_key` KEY8F 分支（~1271–1279）、`_render`（~1215–1219）、`CAPTIONS`（~1168–1172）、KEY91 分支（~1294–1299）。

### 5.3 审计数字对照（防再写错）

- `git rev-list --count d37dd26^..1a87b45` = **26**；含 c6e5e58 = 27；当前 HEAD 3e6fb9d 内含更后面的审计提交（按实际再算）。
- tracked：92c0470=3782、36878c2=3803、1a87b45=3805、c6e5e58=3806；v19 新增 = **+21**。
- 独立审计复跑全量：529 passed, 1 skipped, 1 warning in 425.22 s；四项 458.3 s；本机 12-17 原值 371.90 s / 404.8 s（并发负载差，非回归）。
- 图 sha：15/15 与审计文档 §10.2 一致；p0 sha `1b87bf35…14cfc` / 16,838,656 B；status sha `efca484d9370`（有正常字体时）；无字体 `e03967db6c5e` / 11,958 B。

---

## 6. 团队与独立复核

- 默认 root 做代码/测试/文档/提交/实点；**子智能体只读**，不写 `k3ii/`、`tests/`、`docs/`。
- 需要时派：`diff-reviewer`（审 M65–M69 diff/测试/文档）、`doc-verifier`（逐项核对审计文档更正与本计划数字）。报告写 `_analysis/review_v20/*.md` 或消息；root 复核采信。
- 共享任务：`team_task_create`（写域只含报告文件/只读字样）→ claim → complete；收尾前 `list_agents` 确认无 running。
- 复核目标不是“再夸一遍”，而是找 **M1 修得对不对、测试是否真的会红、数字与报告是否一致**。

---

## 7. 风险、止损与叫停

| 风险 | 触发 | 动作 |
|---|---|---|
| 时间不够 | T0 晚 / 用户给短窗 | 保 A1→A2→A3→A5→A6；A4/A7 记未做 |
| 全量/verify 不绿 | 改代码引入回归 | 保留原日志；修或回退到上一绿 commit；不写“通过” |
| 字体/AV 解释不清 | 报告需分类 | 用对照复核的限定语；不把 first-chance 写成零 |
| 桌面被占用 | 实点守卫失败 | 不点 / 不造证据，记未完成 |
| soak 中途被打断 | 用户叫停 | 保存 ledger 如实（e62 先例）；不把 0/3 当 3/3 |
| 改文档导致 doc audit 命中 | 新段落触发 E54 旧词 | 改写措辞/加 E54 更正说明；保持 0 未解释 |
| 测试数没同步 | consistency 红 | 改 README + 最新入口第一个 `**N 项**` |
| 会话中断 | 无消息 | 每片小提交 + 记录；恢复后从最后绿 commit 接着 |

**叫停收尾清单（用户说停时 10 分钟内）**：① 停 job、关窗、确认 python 0；② git status / 未提交改动要么验证提交要么回退；③ `--fast` + consistency + doc audit；④ 写“停在哪/哪些未完成”到记录；⑤ 提交并中文汇报。**未验证的就不写进最终状态。**

---

## 8. 明确不做（v20）

1. 不在 A1–A6 前开新屏/Control Panel 新版式/新功能。
2. 不重开已结案逆向（0x91/0x21、DISP↔INFO、P0、排版/触发/推帧/采样/消费/116 槽/设备中断/cache 时序）。
3. 不改独立审计报告正文；不删改“对照复核”的记录；不改镜像/检查点/冻结基线。
4. 不把宿主 PIL 近似说成固件像素/真机截图；不把手册示例值说成机内状态。
5. 不假造实点；不把错位点击归因；不把未完成写成通过。
6. 不为了凑数写空断言；每次加测试都要能失败（先红后绿）。
7. 不做无根据的新功能；不引入新依赖/联网。

---

## 9. 交付物

| # | 交付 | 文件（建议） |
|---|---|---|
| 1 | 本计划 | `docs/PENTAX-K3II-自主长程计划-v20.0-2026-12-18.md` |
| 2 | 逐小时/切片记录 | `docs/PENTAX-K3II-自主推进-v20.0-2026-12-18.md` |
| 3 | m65 报告 | `_analysis/m65_m1_caption_fix.md` |
| 4 | m66 报告 | `_analysis/m66_audit_corrections.md` |
| 5 | m67 报告 | `_analysis/m67_evidence_hardening.md` |
| 6 | m68 实点 | `_analysis/m68_playback_clicks.md` + 证据图 |
| 7 | m69 soak | `_analysis/m69_soak_e63.md` + `_analysis/soak/e63/soak_result.json` |
| 8 | 收口/入口 | `docs/PENTAX-K3II-收口-v20.0-2026-12-18.md`、`docs/PENTAX-K3II-当前入口-2026-12-18.md` |
| 9 | 代码/测试 | `k3ii/ui/realscreen.py`、`tests/test_ui_realscreen.py`、`tests/test_host_fwstate.py`、`_analysis/check_all.py` 等 |

---

## 10. 变更记录

| 时刻（本机） | 版本 | 变化 |
|---|---|---|
| 2026-12-18 00:18–00:25 | v20.0（规划版） | 新建。汇总 12-17 v19 收口 + 12-18 独立审计（M1/D1–D9）+ 对照复核；定 A1–A6 + A7；默认 5 小时单档，未启动执行。 |
