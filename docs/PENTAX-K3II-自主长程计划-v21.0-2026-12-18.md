# PENTAX K-3 II 模拟器 · 自主长程计划 v21.0（2026-12-18 晚场）

> 触发：用户 2026-12-18 18:41:55 本机：“继续进行长程自主任务”。前序：v20.0 于 07:30 收尾（HEAD 513a84f；533 passed；e66 3/3；final clean-clone；见 [收口 v20.0](PENTAX-K3II-收口-v20.0-2026-12-18.md)）。
> T0 = 2026-12-18 18:41:55 +08:00；新 goal `goal-df67c384-ca39-4472-a6cd-47a942da3658` active。用户未指定新截止时刻：本阶段持续到 v21.0 目标达成并收口，或用户叫停；不以估算时间代替 Get-Date。

## 0. 起点与不变约束

- 仓库 `F:\gfx100s-emulator\pentax`，HEAD `513a84f`，树干净；533 collected / 533 passed；AV 148/run 仍在。
- 不变：不改镜像/检查点/冻结基线；不重开已结案逆向；不把宿主 PIL 近似写成固件像素/真机截图；不虚报 AV/测试/数字；所有时刻 Get-Date。
- 现有工具：`sandbox_gate.py --fast`（~31–40 s，三项+pytest SKIP）、全量（~6–7 min）、`verify_evening`（16 项）、`m41_doc_audit`（162/162/0）、`consistency_check`、clean-clone；子代理 routea / av-investigator / diff-reviewer。

## 1. 候选工作与优先级

| 序 | 候选 | 价值/风险 | 判定 |
|---|---|---|---|
| A1 | **A 模式证据加固**：文字 bbox 适框、逐字段文字/归属 golden、ink 仍 24 项；补进现有 test（尽量不增测试数） | 中高价值、低风险；闭合 review S-1 残余 | 做 |
| A2 | **审计遗留低风险清理**：`select_implemented` 语义（加 `host_demo_only`）、旧 docstring 文案（run_ui/realscreen）、`fields_drawn` 说明、`_pb_detail_kind` 残留评估 | 中价值、低-中风险；需回归 | 做（逐项小步） |
| A3 | **AV 148/run 噪声根因**：av-investigator 最小复现/定位/可否安全消除 | 高价值但未知；先调查后决策 | 调查中；只做证据充分的缓解 |
| A4 | **Control Panel 另两套版式**（Live View、C 模式）：routea 只读设计 → 决定范围 → 实现/切换演示/测试 | 最大可选功能；工作量 1.5–3h；注意状态机/用户可达性 | 设计先行；若范围可控则做 |
| A5 | 其它：竖直版式/Electronic Level 等 | 可选，低优先 | 不做（除非前项完成且明显有余力） |

## 2. 执行顺序（动态调整）

1. **A0 侦察**：Get-Date、goal、HEAD/status、基线 collect、记录起点；写本计划；发 routea 设计任务、av-investigator 调查任务。
2. **A1 A 模式证据加固**：先设计要断言什么（文字 bbox/字段归属），改 test → 正常 + 无字体(25 passed,3 skipped) → `--fast`；记录并提交。
3. **A2 清理**：逐项评估（每项独立 commit/测试）：`host_demo_only` alias、stale docstrings、`_pb_detail_kind` 清残留（若动状态机必须 BFS 全量/回归）、README 历史折叠（谨慎）。
4. **A3 AV**：看 av-investigator 报告；若有安全修复→小步改 + 验证 AV 条数/全套；否则记录根因/缓解边界，更新审计/入口。
5. **A4 Control Panel Live View/C**：看 routea 设计；若可行，按 m73 模式做（render/常量/状态/切换键/caption/测试/预览/文档）；若不可行或风险大，保留设计报告并如实记录未做。
6. **A5 复核**：diff-reviewer 只读复核；整改。
7. **A6 收口**：全量 gate（期望 533 或新计数全 passed/0 skipped）、verify_evening、AV 计数、doc audit、consistency、soak（如代码改动：新 e67/e68 3/3）、clean-clone；写 v21 收口/入口/记录/README；提交；更新 goal。

## 3. 验收（v21.0）

- 每个完成项有：报告（`_analysis/m74_*.md` 等）+ tests + 回归/门禁 + commit；未做项在收口如实列。
- 测试数变化必须同步：当前入口、README、审计文档、consistency；doc audit 162/162/0 保持。
- AV：若未根除，不得写“日志干净”；若无改动，继续如实写 148/run。
- 不早停：goal 保持 active 直至 v21 收口完成；若用户叫停按停收清单 10 分钟内收尾。

---

## 4. 执行结果追记（2026-12-18 20:03 本机）

- A0–A6 全部完成：A1 m74、A2 m75、A3 AV 根因、A4 m76、A5 复核、A6 收口。
- 测试 533→**536**（m76 +3）；全量 **536 passed, 0 skipped, 1 warning in 490.90 s**；四项 532.2 s；AV 148；e67 3/3（每 run 536；mean 465.78 s；AV 148/run；source_dirty []）。（完整见 [收口 v21.0](PENTAX-K3II-收口-v21.0-2026-12-18.md) 与 [自主推进 v21.0](PENTAX-K3II-自主推进-v21.0-2026-12-18.md)。）
- AV 148 = 91 mem_map + 57 emu_start；unicorn 2.1.4 Windows TCG lazy-commit；不改生产代码。
