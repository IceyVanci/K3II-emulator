# v20 m73 复核整改 · 最终确认（diff-reviewer） — HEAD e7447b9

> 2026-12-18 06:04–06:12 本机；仓库 `F:\gfx100s-emulator\pentax`；HEAD `e7447b9`；复核开始工作树 clean；唯一写入本文件；未改 tracked；未跑全量（仅轻量）。核心提交：`95d59f0`（m73 复核整改）。
> 未复核：全量/verify/selfcheck/demo 未重跑（只读 `m73_gate_full_533_final2.txt` 与 e66 ledger）；`tests/test_ui_realscreen.py` 28 条整文件未重跑（仅 3 条非 tmp 测试 normal+fallback）；clean-clone 未重跑。

## 0. 结论

**上一轮 M-1 / S-1 / S-2 / S-3 / N-1 / N-2 / N-3 全部闭合，未发现新的阻断/应修项。** 可收口。仅 1 条已自曝的可选残余（文字 bbox 适框未断言；m73 报告 `:22` 已写明，whole-image sha golden 覆盖了像素回归）。

- **M-1 闭合**：`tests/test_ui_realscreen.py` 新的 A test 与既有 status ink test 都在开头 `_font(7).path` 非 str 时 `pytest.skip`（`:376-378`、`:487-489`），wrap test `:335-337` 保持 skip。实测（只跑 3 条非 tmp 测试）：正常字体 **3 passed（0.46 s）**；`WINDIR=C:\__no_such_windir__` → **3 skipped（0.07 s）**（3 条 skip 原因分别=wrap 100px / A 模式 24/28 版式 / m70 26 ink）。报告称整文件无字体 25 passed,3 skipped（m70 时点 26/1 → m73 后 28 条 25/3）合理。
- **S-1 闭合**：`PANEL_A_RECTS_GOLDEN` 独立 24 rect golden（实测 `== PANEL_A_FIELD_RECTS` True）；monkeypatch `_text` 捕获值文字 golden（`ISO AUTO Setting`、`Adjustment Range`、`100-3200`、`HDR`、`ISONR`、`NR`、`AF.S`、`JPEG`、`SR`、`05/05/2015  10:30 AM`，并断言 `200-6400`/`AF.C`/`RAW` 不在）；整图 PNG sha `e0759a4e8bcd` golden（实测 current render 同 sha）。test 正常字体单跑通过。残余（已披露）：31 处文字 bbox 适框、逐字段归属独立 golden 未做 → 报告 `:22` 写明「24 项区域 ink+几何+值文字，而非语义证明」。
- **S-2 闭合**：`6 mode/6 模式/6-mode` 已全改 A mode（`realscreen.py:6,22,209,445,464`、m73:4、m71:1、入口:28；grep 仅剩「6 mode→A mode」的整改叙述）。
- **S-3 闭合**：审计文档 R2 `:214` 改为「两轮 49/49 guard=OK、11 键、16/16 画面」；R1 `:213` 改为 e64 3/3 / e63 弃用说明；`:16` 与 R7 `:219` 改「m73 后 28 条：无字体 25 passed,3 skipped；正常 28」。
- **N-1 / N-2 / N-3 闭合**：m73 `:19` floors 改「约 32–39%；floor/actual 31.8–38.5%」；README `:308` 标题 `m45 → m73`；README `:321` 与审计 R4 `:216` 加入 #28 推断箭头/星=质量/手形→SR/#3 语义说明。
- **e66 / 终检一致**：e66 `state=finished, runs_completed=3, resumed=true`，3 runs 全 `status ok`（341.87 / 343.44 / 350.22 s），tests `[533,533,533]`，AV `148`/run，`source_dirty_runs []`，heads `95d59f0`，git_at_start `95d59f0` source_dirty false。`m73_gate_full_533_final2.txt`：533 passed, 1 warning in **360.29 s**（360.9 s）/ verify_all 19.2 / verify_lv 10.8 / consistency 0.6 / 四项 **391.4 s** / AV 148 → 与报告一致。`git diff 95d59f0..HEAD -- k3ii tests run_ui.py` 为空（e66 与终检后仅文档/soak/clone 变化，代码同被测版本）。
- **未发现新问题**。轻量核验：`pytest --collect-only -q -o addopts= -p no:cacheprovider` → **533 collected in 0.20 s**；当前 `render_panel` sha `e0759a4e8bcd`；`PANEL_A_INK_FLOORS` 24 项；`PANEL_A_RECTS_GOLDEN==PANEL_A_FIELD_RECTS` True。

## 1. 残余 / 可选（不阻断）

- **R-1（可选，已披露）**：设计 §4.4 的 `textlength/textbbox` 文字适框断言、逐字段归属 golden 仍未实现；m73 报告 `:22` 已明示「未做…仍是区域 ink+几何+值文字，而非语义证明」。whole-image sha golden 已把当前环境像素回归钉死；如需补，可后置。
- 观察（不记问题）：`e66` ledger 的 `started_at` 为 null（resumed ledger），报告以 runs/`finished_at` 为准；不影响 3/3 判定。

## 2. 证据摘要（命令输出）

```text
HEAD e7447b9；git status 复核开始=clean；关键提交 95d59f0 → 6eff003（终检 533/360.29 s，e66）→ 20e85d7（收尾文案）→ e7447b9（final clean-clone）。
normal: pytest 3 non-tmp tests（wrap + status ink + panel A）→ 3 passed in 0.46s。
nofont: WINDIR=C:\__no_such_windir__ 同 3 tests → 3 skipped in 0.07s；skip 行 :337 / :489 / :378。
collect → 533 tests collected in 0.20s。
PANEL_A_RECTS_GOLDEN == PANEL_A_FIELD_RECTS → True；floors=24；render_panel sha[:12]=e0759a4e8bcd。
e66 ledger: state finished / runs 3 / tests [533,533,533] / av [148,148,148] / source_dirty_runs [] / heads [95d59f0] / resumed true。
final2 gate log: 533 passed, 1 warning in 360.29s (0:06:00) / AV 148 行 / verify_all 19.2 / verify_lv 10.8 / consistency 0.6 / 全部通过 391.4 秒。
git diff --stat 95d59f0 HEAD -- k3ii tests run_ui.py → 空（被测代码=终态代码）；git diff 95d59f0 HEAD → 仅文档/soak/clean-clone 记录。
```

## 3. 已验证 OK（闭合清单）

- M-1 fallback skip（wrap / A 版式 / m70 ink 三处）→ 无字体 25 passed,3 skipped（3 条 skip 实测，其余 25 未重跑）。
- S-1 独立 rect golden、`_text` 值文字 golden、整图 sha golden；测试 normal 通过；未做 bbox 已自曝。
- S-2 A mode 文案；S-3 R1/R2 旧数字；N-1 floors 比例；N-2 README 标题；N-3 #28 披露。
- e66 3/3 + 复核后终检 533/360.29 s/391.4 s/AV148 与文档一致；533 collect；代码在 e66 后未再改。

