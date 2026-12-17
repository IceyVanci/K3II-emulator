# PENTAX K-3 II 固件模拟器 · 收口 v20.0（2026-12-18 · 审计整改 + 验证加固）

> 执行窗口：T0 **2026-12-18 03:14:10** 本机（goal；目标持续到 **07:30**）→ 主整改 + 终检 **04:30 完成**；继续 A7 → 05:04 首检 533 passed → **05:39 复核后终检 533 passed（360.29 s / 391.4 s）**；e66 3/3（见 §7.1）。
> 计划：[自主长程计划 v20.0](PENTAX-K3II-自主长程计划-v20.0-2026-12-18.md)；记录：[自主推进-v20.0](PENTAX-K3II-自主推进-v20.0-2026-12-18.md)；入口：[当前入口-2026-12-18](PENTAX-K3II-当前入口-2026-12-18.md)。
> 审计链：[审计文档-2026-12-17](PENTAX-K3II-审计文档-2026-12-17.md)（c6e5e58 自报快照）→ [独立审计报告-2026-12-18](PENTAX-K3II-独立审计报告-2026-12-18.md) → [对照复核-2026-12-18](PENTAX-K3II-独立审计报告-对照复核-2026-12-18.md) → [diff-reviewer](../_analysis/review_v20_diff.md) / [复查](../_analysis/review_v20_fixes.md)。全部数字本机实测并标时点。

## 0. 一句话

v20.0 = 对 [独立审计报告-2026-12-18](PENTAX-K3II-独立审计报告-2026-12-18.md) 的**整改闭环**，不新增屏幕：**m65 修 M1 → m66 更正审计文档 → m67 验证/门禁硬化 → m68 Playback 实点 → m69 e64 soak 3/3 → m70 26 项 ink 守卫**；终检 **532 passed, 0 skipped, 1 warning in 357.06 s**、`check_all` 389.2 s、verify_evening 16 OK、doc audit 162/162/0、e64 3/3；独立 diff-reviewer 两轮复核闭合。

## 1. 时间线（本机）

| 时刻 | 事件 |
|---|---|
| 03:14:10 | T0：HEAD daa03d1、clean、530 collected；`--fast` 50.8 s |
| 03:15–03:19 | **m65**：修 M1 + 2 回归（530→532）；fast 41.4 s |
| 03:19–03:24 | **m66**：审计文档更正（D1–D9 + 证据范围）+ 旧文案；doc audit 162/162/0 |
| 03:24–03:33 | **m67**：skip→S1 真断言；字体条件化；`check_all` AV 计数；AST import；全量 **532 passed, 0 skipped / 453.73 s**，四项 491.6 s，AV 148 |
| 03:34–03:39 | **m68** 首轮实点 32/32 guard OK |
| 03:39:55–03:58:13 | e63 3/3 但 run3 source_dirty（补测开窗产生 debug.log）→ 弃用、移 refs |
| 03:50–04:04 | diff-reviewer 复核 + 整改（S-1 补测 17 clicks → 49/49、16/16；S-2/S-3/N-1/N-3；M-1 审计文档追改）；**m70** 26 项 ink 守卫 |
| 04:02:23–04:20:20 | **e64 干净 3/3**：532 passed×3；AV 148/run；source_dirty_runs [] |
| 04:21–04:23 | `verify_evening` **16 OK / 0 FAIL**；selfcheck 4 源 OK；demo exit 0 |
| 04:24–04:30 | **终全量**：532 passed, 0 skipped, 1 warning in 357.06 s；四项 **389.2 s**；AV 148 行；exit 0 |

## 2. 审计发现 → 整改对照（全部闭合，除注明）

| 审计发现 | 处置 | 证据 |
|---|---|---|
| **M1**（Movies→浮层→DISP 取消 caption 错回 Still） | **m65 修**（按 `_pb_detail_kind` 选 caption）；清 kind 残留；+2 tests（序列 + 全态 BFS） | `_analysis/m65_m1_caption_fix.md`；BFS 3720 状态 0 mismatch（旧 5460/60） |
| D1 commit 30；D5 +22 | 审计文档改 **26**（含审计提交 27）；v19 新增 **+21** | 审计文档 §1/§9 |
| D3 clean-clone 口径 | 标 36878c2（3803+2=3805）、3807/3808；审计文档 §2/§5 | 审计文档 §2 |
| D4 skip 归因 | m66 改行为条件 skip；**m67 改 S1→byte5.bit4 真断言**（7 passed→0 skipped） | `_analysis/m67_evidence_hardening.md` |
| D6 AV 噪声 | 审计文档 R1/§0-7/§7-B + AV 计数入 `check_all` 成功输出；e64 记 148/run（不写 0） | `_analysis/m69_soak_e63_e64.md` |
| R7 跨环境字体 | 审计文档改述；m67 条件化 → m70 改 fallback 时 `pytest.skip`；m73 后 28 条：无字体 **25 passed,3 skipped**（wrap/A 版式/status ink），正常 **28 passed** | `_analysis/m70_evidence_seeds.md`、`review_v20_m73.md` |
| C20 占位 / C21 范围 | 审计文档逐屏细述；C21 限定仅渲染模块，写清 4 矩阵键 + 2 折叠键 | 审计文档 §5/§6 |
| D8 旧文案 / D9 措辞 | m66 清 `run_ui.py`/`run_demo.py`/`realscreen.py` 旧文案 + README/入口 no-CPU 限定；撤“不影响三条硬声明” | `_analysis/m66_audit_corrections.md` |
| 证据强度（空黑名单/常量导出等） | **m70** 26 项逐项 ink 守卫 + #21 全徽章框；其余边界仍在文档明示（`fields_drawn` 常量等） | `_analysis/m70_evidence_seeds.md` |
| 独立复审 | 12-18 独立报告覆盖 m59–m62；v20 又经 diff-reviewer 两轮复核（review_v20_diff/fixes） | `_analysis/review_v20_*.md` |

**未闭合/未做（不谎报）**：AV 根因；AF 经 mode3 写 byte5；矩阵采样失败静默 no-op 的直接实点；Control Panel 手册真版式；其它近似边界。见 §5。

## 3. 终值（04:30 本机）

| 项 | 值 | 证据 |
|---|---|---|
| 测试 | **532 collected / 532 passed, 0 skipped**（m67 起；源 def 518）；1 warning（pytest cache 权限） | `pytest --collect-only`；终 gate |
| 终全量 gate | **pytest 357.06 s（357.8 s）**；verify_all 20.1、verify_lv 10.7、consistency 0.7 → **四项 389.2 s**；AV **148 行**；exit 0 | `_analysis/m69_gate_full_532_final.txt` |
| m67 全量（前次） | 532 passed, 0 skipped, 453.73 s；四项 491.6 s；AV 148 | `_analysis/m67_gate_full_532.txt` |
| verify_evening | **16 OK / 0 FAIL**；exit 0；脚本已加范围声明 `范围：E36–E54 子集（不含 m59–m62 / 路线 A）`（04:45 重跑） | `_analysis/m69_verify_evening.txt`；`_analysis/verify_evening.py` |
| 其它 | doc audit 162/162/0；consistency 一致；selfcheck 4 源 OK；demo --fast exit 0；fast 31.1 s（m70 后） | 记录/日志 |
| soak e64 | **3/3 ok**；每次 **532 passed**；duration 366.08 / 355.71 / 355.10 s（mean 358.96）；AV 148/run；`source_dirty_runs []`；heads [75019c2] | `_analysis/soak/e64/soak_result.json` |
| 基线/镜像 | 3,539,094 / 1,247 / 37 / 0 / `Root` 未动；镜像 sha `1B87BF35…14CFC` 未改 | verify_all |
| 实点 | 两轮 **49/49 guard=OK**、**16/16** 画面、11 键；截图 `06ad0df0fe24` | `_analysis/m68_playback_clicks.md` |
| clean-clone（04:32–04:33） | **通过**：3827 文件 = tracked 3825 + 2 资产；selfcheck 4 源 OK；聚焦 42 passed（3.13 s）；fast 32.3 s；demo exit 0 | `_analysis/m69_clean_clone_v20.md` |

## 4. 提交（本段）

| 提交 | 内容 |
|---|---|
| d538dcc | m65 M1 修复 + 回归 |
| 63336bf | m66 审计文档更正 + 旧文案 |
| fb7718a | m67 验证/门禁硬化 + 全量门禁 |
| b536c6d | m68 Playback 实点 + 截图 |
| 75019c2 | 复核整改（M-1/S-1/S-2/S-3/N-1/N-3）+ m70 ink/字体 skip |
| （本文件所在提交） | 收口 v20.0 / 当前入口 12-18 / e64 记录 / README 指针 |

更早：daa03d1（v20 计划）、3e6fb9d（审计报告+对照复核）、c6e5e58（审计文档）。

## 5. 诚实边界 / 未完成（照旧）

1. **AV 148/run 仍在**（unicorn mem_map first-chance；exit 0、532 passed；根因未定位）。不能把“e64 3/3”读成“日志干净”。
2. **AF 经 mode3 写 byte5**仍不成立（不在该快路径）；m67 只证 S1→bit4。
3. **CUA systemInput** 审批超时（未发出输入）；真鼠标用 m51 风格 Win32 守卫；CUA 只观察/截图；矩阵采样失败静默 no-op 未直接实点。
4. Control Panel 在 m73 前是 4×7 字段索引格；**m73 后是 A 模式 24/28 字段近似版式**（不是 28/28；Live View/C 模式两套未做；非像素级）；#3 语义、#14/#23 引线矛盾、`fields_drawn` 常量、golden 来源等近似/边界照旧。
5. 不重开已结案逆向；不改镜像/检查点/冻结基线；不把宿主 PIL 近似说成固件像素/真机截图。

## 6. 下一步

- 04:30 → 07:30：继续 A7 拉伸（证据/打磨）与复核；到 07:30 再最终收口。
- 未完成保留：AV 根因、矩阵采样失败实点、Control Panel 的 Live View/C 模式两套等（见 §5 / 审计 R 项）。

---

## 7. A7 后记（04:36–05:04 本机；最终终检）

- **m71**（04:36–04:38）：TkApp 按键分发接线测试（matrix4 → `tap_matrix`；S1/KEY91 → tap(mode3/2)；AF/S2/KEY8F/KEY90/PLAY 纯 UI；press+release 门控）；`_analysis/m71_ui_dispatch_test.md`；27 passed，count 仍 532。
- **m72**（04:44–04:45）：`verify_evening.py` 范围声明（仅 E36–E54 子集，不含 m59–m62/路线 A）；重跑 16 OK；`_analysis/verify_evening.py`。
- **m73**（04:54–05:04）：**Control Panel A 模式 24/28 字段近似版式**：`PANEL_A_IDS/FIELD_RECTS/SELECTED_ID`; 5 列×3 行 + header/选中值行/底行; #5 ISO AUTO Setting 高亮; 24 项 ink guard; new test `test_panel_a_mode_layout_and_ink_guards`; caption/docstring/help/README updated; 预览重生成 panel `e0759a4e8bcd`（19956 B）、four `37fd5ab41f03`（85548 B）；旧 4×7 已退。**24/28 不是 28/28**；23–26 属 C 模式未画；Live View/C 模式未做；图标为扫描近似（#28 推断占位、#20 星=质量推断）。`_analysis/m73_control_panel_a.md`、`m71_control_panel_design.md`。
- **A7 首检（05:00–05:04；复核后终检见 §7.1）**：`pytest 全量` **533 passed, 1 warning in 341.43 s**（342.0 s）；verify_all 19.3、verify_lv 10.3、consistency 0.6 → **四项 372.2 s**；**AV 148 行**；exit 0。`verify_evening` 16 OK / 0 FAIL；selfcheck 4 源 OK；demo `--fast` exit 0；doc audit 162/162/0；consistency 一致。测试 **533 collected**（源 def 519；较 m70 的 532 是 m73 新增 1 test）。
- 边界：AV 148/run 仍在；Control Panel 的 A 模式为 480×320 重排近似（非扫描直译，非像素级）；m71–m73 只动宿主 UI/测试/文档，未动固件、镜像、基线。

### 7.1 m73 复核整改 + e65（05:10–05:37）

- **e65**（05:10:28–05:27:39，HEAD 48069b4）：**3/3 ok，每 run 533 passed**；durations 345.99/343.86/341.60 s（mean 343.82）；**AV 148/run**；`source_dirty_runs []`、heads [48069b4]；`_analysis/soak/e65/soak_result.json`、`m73_soak_e65.md`。
- **diff-reviewer m73 复核**（`review_v20_m73.md`，05:10–05:22）：M-1 字体 fallback 回归 → 修：A test + status ink test 均 fallback `pytest.skip` → 无字体 **25 passed,3 skipped**（正常 28 passed）；S-1 加 `PANEL_A_RECTS_GOLDEN` 独立 golden + `_text` 值文字 golden + 整图 sha golden（**仍未做 31 文字 bbox 适框/逐字段归属证明，m73 报告/README 明写粗证**）；S-2 「6 mode」→「A mode」；S-3 R2→49/49、16/16（R1 已在 e64 后更新，复核所指“下轮续 e63”为旧读）；N-1 floors 比例→31.8–38.5%；N-2 README 标题 m45→m73；N-3 #28 推断披露进 README/R4。
- 复核后：normal `tests/test_ui_realscreen.py` **28 passed**；无字体 25 passed,3 skipped；`pytest --collect-only` 533。e65 之后仅测试/文档文字变更，生产渲染逻辑未改。
- **复核整改后终检（05:35–05:39，95d59f0）**：`pytest 全量 360.9s` / **533 passed, 1 warning in 360.29 s** / AV 148 / verify_all 19.2 / verify_lv 10.8 / consistency 0.6 → **四项 391.4 s**；exit 0。日志 `_analysis/m73_gate_full_533_final2.txt`。（m73 首检 05:04：341.43 s / 372.2 s，也 533 passed。）
- **e66（05:39:31–05:58:47，HEAD 95d59f0）**：3/3，每次 **533 passed**；durations 341.87/343.44/350.22 s（mean 345.18）；AV 148/run；source_dirty_runs []；run3 因 goal-round 边界中止后 `--resume --runs 1` 补跑（ledger resumed=true）。`_analysis/soak/e66/soak_result.json`、`m73_soak_e66.md`。
- **final clean-clone（06:02–06:03，HEAD 20e85d7）**：**3836 = tracked 3834 + 2 资产**；selfcheck OK；focused 43 passed（3.09 s）；fast 31.4 s；demo 0。`_analysis/m73_clean_clone_v20_final.md`。
- **复核确认（06:07）**：diff-reviewer 最终确认 M-1/S-1/S-2/S-3/N-1/N-2/N-3 全部闭合，无新阻断/应修；见 `_analysis/review_v20_m73_fixes.md`。

---

## 8. 定时收尾（2026-12-18 07:30:18 本机）

- 目标窗口 **03:14:10 → 07:30** 到达（07:30:18 `Get-Date` 确认）；到点后不再改动代码/文档（本段与收尾提交除外）。
- 到点前最后快照：收尾提交前 HEAD **d1098ff**；树 clean；python 0；**533 collected**；`m41_doc_audit` 162/162/0；consistency 一致；`sandbox_gate.py --fast` **31.4 s**（verify_all 19.9 / verify_lv 10.8 / consistency 0.7 + pytest SKIP）；此前终检 533 passed / 360.29 s / 391.4 s；e66 3/3；verify_evening 16 OK；final clean-clone 3836=3834+2。
- 最后代码/测试改动 = 95d59f0；之后只有文档/记录/clean-clone/复核报告变更。
- 仍未解决：AV 148/run 根因；矩阵采样失败 no-op 的实点；Control Panel 的 Live View / C 模式；31 文字 bbox 适框/逐字段归属未独立 golden（区域 ink+值文字+hash 粗证）。
