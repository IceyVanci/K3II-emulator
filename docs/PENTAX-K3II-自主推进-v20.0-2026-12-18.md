# PENTAX K-3 II · 自主推进 v20.0（2026-12-18）

> 计划：[自主长程计划 v20.0](PENTAX-K3II-自主长程计划-v20.0-2026-12-18.md) · 审计链：[审计文档](PENTAX-K3II-审计文档-2026-12-17.md) → [独立审计报告](PENTAX-K3II-独立审计报告-2026-12-18.md) → [对照复核](PENTAX-K3II-独立审计报告-对照复核-2026-12-18.md)。
> T0 = **2026-12-18 03:14:10** 本机（goal round 1；目标持续到 **07:30**）；时间全部 `Get-Date` 实测。

## 时间线

| 时刻（本机） | 事件 | 证据 |
|---|---|---|
| 03:14:10 | T0 复核：HEAD daa03d1，clean，python 0 | git 状态 |
| 03:14–03:15 | 530 tests collected（0.50 s）；`--fast` **50.8 s** exit 0：verify_all 32.2 / verify_lv 16.8 / consistency 1.9（pytest SKIP） | T0 gate |
| 03:15–03:17 | **m65** 修 M1 + 2 条回归测试（530→532）；聚焦 27 passed（2.33 s）；fast 41.4 s exit 0（25.7/14.3/1.4） | `_analysis/m65_m1_caption_fix.md`、`_analysis/m65_fast_gate.txt` |
| 03:17–03:19 | 测试数同步 README + 当前入口（530→532）；consistency 全部一致；doc audit 162/162/0；提交 m65 | 见下 |
| 03:19–03:24 | **m66** 审计文档更正（头部 12-18 block + 逐项涉及 §0/§1/§2/§5/§6/§7/§8/§9/§10）+ 旧文案清理；27 passed；doc audit 162/162/0；consistency 一致 | `_analysis/m66_audit_corrections.md` |
| 03:24–03:26 | **m67** 验证/门禁硬化（skip 真断言 7 passed、0 skipped；无字体 27 passed；AV 计数；AST import） | `_analysis/m67_evidence_hardening.md` |
| 03:25–03:33 | **m67 全量 gate**：**532 passed, 0 skipped, 1 warning in 453.73 s**；四项 491.6 s；**AV 148 行**；exit 0 | `_analysis/m67_gate_full_532.txt` |
| 03:34–03:39 | **m68** Playback 实点：CUA 观察/截图；CUA 默认 click 无效、systemInput 审批超时；Win32 守卫点击 **32/32 guard=OK、0 SKIP**、11 键全覆盖；M1 取消路径实点 page=pb_detail_movie；截图 `06ad0df0fe24` | `_analysis/m68_playback_clicks.md`、`m68_click_log.md`、`docs/images/k3ii-realscreen-m68-m1-cancel.png` |
| 03:50–04:04 | **复核整改**（diff-reviewer `review_v20_diff.md`）：查 M-1 审计文档追改；m68 补测 17 clicks（4WL select1→0、Still p1→p2→p1、pb_detail_p2；总 **49/49**、**16/16** 页）；m70 26 项 ink 守卫 + fallback skip；S-1/S-2/S-3 修 | `_analysis/review_v20_diff.md`、`m70_evidence_seeds.md`、`m68_click_log2.md` |
| 04:02–04:20 | **e64 soak（最终）**：3/3 ok，每 run **532 passed**；durations 366.08/355.71/355.10 s（mean 358.96）；**AV 148/run**；**source_dirty_runs []**；HEAD 75019c2 | `_analysis/soak/e64/soak_result.json`、`m69_soak_e63_e64.md` |
| 04:21–04:30 | **A6 终检**：verify_evening **16 OK / 0 FAIL**；selfcheck 4 源 OK；demo exit 0；doc audit 162/162/0；consistency 一致；**终全量 532 passed, 0 skipped, 1 warning in 357.06 s；四项 389.2 s；AV 148 行**；exit 0 | `_analysis/m69_verify_evening.txt`、`_analysis/m69_gate_full_532_final.txt` |
| 04:32–04:33 | **clean-clone v20**（HEAD 2d31c8f）：3827=3825+2；selfcheck OK；聚焦 42 passed；fast 32.3 s；demo 0 | `_analysis/m69_clean_clone_v20.md` |
| 04:36–04:38 | **A7 / m71**：TkApp 按键分发接线测试（matrix4 → tap_matrix、S1/KEY91 折叠、AF/S2/KEY8F/KEY90/PLAY 纯 UI、press+release 门控）；27 passed；count 仍 532 | `_analysis/m71_ui_dispatch_test.md` |
| 04:39–04:53 | **m71 设计**（routea 只读）：`m71_control_panel_design.md`（196 行；A 模式 24/28 字段、坐标/值/golden/guard 设计）；未改代码 | 设计报告 |
| 04:54–05:04 | **A7 / m73**：Control Panel **A 模式 24/28 字段**近似版式；`PANEL_A_*` + 重写 render_panel + caption + new test + 新图 panel `e0759a4e8bcd` / four `37fd5ab41f03` | `_analysis/m73_control_panel_a.md`、`m71_control_panel_design.md` |
| 05:00–05:04 | **m73 终检**：**533 passed, 1 warning in 341.43 s**；四项 372.2 s；AV 148 行；exit 0 | `_analysis/m73_gate_full_533.txt` |
| 05:04–05:05 | m73 后 `verify_evening` 16 OK / 0 FAIL；selfcheck 4 源 OK；demo exit 0；doc audit 162/162/0；consistency 533=533 | 记录 |
| 05:10–05:27 | **e65 soak**（HEAD 48069b4，533 tests）：3/3 ok，每 run **533 passed**；durations 345.99/343.86/341.60 s（mean 343.82）；AV 148/run；source_dirty_runs [] | `_analysis/soak/e65/soak_result.json`、`m73_soak_e65.md` |
| 05:28–05:37 | **m73 复核整改**（review_v20_m73）：fallback skip（A test + status ink → 无字体 25 passed,3 skipped）；独立 rect/value/hash golden；6 mode→A mode；R2 49/49；floors 31.8–38.5%；README 标题 m45→m73；#28 披露 | `_analysis/review_v20_m73.md` |
| 05:35–05:39 | **复核整改后终检**（95d59f0）：pytest 360.9 s / **533 passed, 1 warning in 360.29 s** / 四项 **391.4 s** / AV 148 / exit 0（首检 341.43 / 372.2） | `_analysis/m73_gate_full_533_final2.txt` |
| 05:39–05:58 | **e66 soak**（HEAD 95d59f0，533）：run1/2 341.25/342.83 s；run3 被 round 边界中止 → `--resume --runs 1` 补跑 349.46 s；**3/3，533 passed×3，mean 345.18，AV 148/run，source_dirty_runs []** | `_analysis/soak/e66/soak_result.json`、`m73_soak_e66.md` |
| 06:02–06:03 | **final clean-clone**（20e85d7）：3836=3834+2；selfcheck OK；focused **43 passed**；fast 31.4 s；demo 0 | `_analysis/m73_clean_clone_v20_final.md` |
| 06:07 | **diff-reviewer 最终确认**：m73 复核整改全部闭合（review_v20_m73_fixes.md）；无新阻断/应修 | 报告 |

## 已做（按计划 A1–A6 + A7 / 复核整改）

- **A1 / m65**：修 `k3ii/ui/realscreen.py` 的 M1（KEY8F 取消按 `_pb_detail_kind` 选 caption）+ `_pb_detail_kind` 残留清理；新增 `test_detailed_movie_overlay_cancel_restores_movie_caption`、`test_playback_caption_matches_state_for_all_reachable_states`。
- 复测修复后序列：page=pb_detail, kind=movie, fields_drawn=28, caption==CAPTION_PB_DETAIL_MOVIE；BFS 3720 状态 0 mismatch（修复前 5460 状态 60 mismatch）。
- **A2 / m66**：审计文档头部加 12-18 更正块 + 逐项改（30→26；skip 行为条件；clean-clone commit；+21；C14/C19 部分成立；C20/C21 范围；R1 AV；R7 字体；D9 撤回；证据范围）；清 run_ui/run_demo/realscreen 旧文案；README/入口 no-CPU claim 限定 + skip wording。见 `_analysis/m66_audit_corrections.md`。
- **A3 / m67**：`tests/test_host_fwstate.py` 的 skip 改真断言（S1→byte5.bit4；7 passed）→ 全量 0 skipped；`test_ui_realscreen.py` 字体断言只在真 Windows 字体路径下；`check_all.py` 成功时打印 AV 计数；`test_realscreen_does_not_touch_machine` 改 AST import 检查。`--fast` 41.9 s；见 `_analysis/m67_evidence_hardening.md`。
- **A4 / m68**：CUA 观察窗口；CUA 默认 click 对 Tk 无效、systemInput 审批超时（未发输入）；改用 m51 风格 Win32 守卫点击（`_analysis/m68_playback_click_probe.py`，11 键中心由 640×132 网格重算、16 个画面 sha 对照）：首轮 32/32 guard=OK，0 SKIP；补测 17 clicks 后 **49/49 guard=OK、16/16 页 visited**（含 4WL 移高亮、Still p1→p2→p1、M1 取消路径）；CUA 截图证明 M1 取消后 caption 为 Movies。见 `_analysis/m68_playback_clicks.md`。
- **复核整改（04:00–04:04）**：diff-reviewer `_analysis/review_v20_diff.md` 报 M-1（审计文档未随 m67/m68 追改）→ 已修（§0/§4/§6-9/§7-B/§7-D/R7 等）；S-1（m68 覆盖缺口）→ 补 17 clicks；S-3 → run_ui 日志移 refs、报告改“归因推断”；N-1 → fallback 时 pytest.skip；N-3 → m66 报告 269→280。
- **A7 / m70**：`STATUS_INK_GUARDS` 26 项（`max(R,G,B)>=60` 区域 ink 阈值约实测 30–49%；#21 full-box ink 197）+ #21 全徽章框加宽；fallback 字体 `pytest.skip`（m70 时点：无字体 26 passed,1 skipped；正常 27 passed；m73 后 28 条：25 passed,3 skipped / 正常 28）。测试数 532→533。见 `_analysis/m70_evidence_seeds.md`。
- **A5 / m69**：e63 3/3 但补测开窗产生 `debug.log` → run3 source_dirty → **弃用并移 refs**；**e64（75019c2）3/3 干净**：每 run 532 passed，durations 366.08/355.71/355.10 s，mean 358.96 s，**AV 148/run**，source_dirty_runs []。见 `_analysis/m69_soak_e63_e64.md`。
- **A6 终检（04:21–04:30）**：`verify_evening` **16 OK / 0 FAIL**；`run_ui --selfcheck` 4 源 OK；`run_demo --fast` exit 0；`m41_doc_audit` 162/162/0；`consistency_check` 全部一致；**final full gate：pytest 532 passed, 0 skipped, 1 warning in 357.06 s；四项 389.2 s；AV 148 行；exit 0**。见 `_analysis/m69_verify_evening.txt`、`_analysis/m69_gate_full_532_final.txt`。
- **收尾文档**：新建 `docs/PENTAX-K3II-当前入口-2026-12-18.md`、`docs/PENTAX-K3II-收口-v20.0-2026-12-18.md`；README/plan 指针更新。04:30 后继续 A7 / 复核（不早停至 07:30）。
- **A7 / m72（04:44–04:45）**：`_analysis/verify_evening.py` 加范围声明（docstring + 末尾 `范围：E36–E54 子集（不含 m59–m62 / 路线 A）`）；重跑 verify_evening **16 OK / 0 FAIL**。
- **A7 / m71（04:36–04:38）**：在现有 `test_run_ui_wires_real_key_order_for_realscreen` 末尾加 TkApp dispatch 接线断言：LIVE/4WL/4WR/4WOK→`tap_matrix`；S1/KEY91→tap(mode3/2)；AF/S2/KEY8F/KEY90/PLAY→只 handle_key；`_on_matrix_tap` 需 press_ok 且 release_ok 才调 handle_key。27 passed（1.66 s）；仍 532。见 `_analysis/m71_ui_dispatch_test.md`。
- **A7 / m73（04:54–05:04）**：Control Panel 从 4×7 字段索引格 → **A 模式 24/28 字段近似版式**（1–22,27,28；23–26 属 C 模式未画）；5 列×3 行 + header/选中值行/底行；#5 ISO AUTO Setting 高亮；24 项 ink 守卫；new test + caption；新图 panel `e0759a4e8bcd` / four `37fd5ab41f03`。A7 首检 **533 passed, 0 skipped, 1 warning in 341.43 s**；四项 **372.2 s**；AV 148；verify 16 OK；selfcheck/demo OK。见 `_analysis/m73_control_panel_a.md`、`m71_control_panel_design.md`。
- **m73 复核整改（05:28–05:37）**：diff-reviewer `review_v20_m73.md` M-1 → fallback skip（A test + status ink）→ 无字体 **25 passed,3 skipped**（正常 28 passed）；S-1 → 独立 `PANEL_A_RECTS_GOLDEN` + `_text` 值文字 golden + 整图 sha golden（bbox 适框仍粗证已声明）；S-2 → A mode 命名；S-3 → R2 49/49、16/16；N-1 → floors 31.8–38.5%；N-2 → README m45→m73；N-3 → #28 披露。**e65**（05:10–05:27）：3/3，533 passed×3，mean 343.82 s，AV 148/run，source_dirty_runs []。
- **复核整改后终检 + e66（05:35–05:58）**：95d59f0 全量 gate：**533 passed, 1 warning in 360.29 s**；四项 391.4 s；AV 148；exit 0。e66 3/3（533 passed×3；341.25/342.83/349.46 s；mean 345.18；AV 148/run；source_dirty_runs []；run3 因 goal-round 边界中止后 `--resume --runs 1` 补跑，ledger resumed=true）；`m73_soak_e66.md`。

| 07:30:18 | **定时收尾**：目标窗口到点（Get-Date）；快照 HEAD d1098ff、clean、python 0、533 collected、doc audit 162/162/0、consistency 一致、--fast 31.4 s；不再改代码/文档 | 本记录 |
