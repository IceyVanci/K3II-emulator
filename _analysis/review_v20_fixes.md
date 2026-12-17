# v20.0 复核整改复查（diff-reviewer） — 75019c2

> 2026-12-18 04:02–04:10 本机；HEAD `75019c2`；工作树仅 root 未跟踪 `_analysis/soak/e64/`；唯一写入本文件；未改 tracked；未跑全量（e64 在跑）。轻量只读：`--collect-only`（0.18 s）、2 条聚焦 test、内存 BFS/状态机复算、日志/ink/链接校验。

## 0. 结论

- **上一轮 3 个必须/应修项已闭合**：M-1 审计文档已按清单追改（仅 §0 row7、§10.3 按 lead 明示待 e64 后）；S-1 补测 17 clicks → **49/49、16/16** 已复核；S-2 README/入口状态已改；S-3 日志已移 refs、归因已改「推断」；N-1 字体 fallback 已 `pytest.skip`；N-3 行数已改。m70 的 26 项 ink 守卫已生效（仍 532 collect）。
- **无新增阻断（无新 M）**；发现 1 条新低级数字错 → 见 §2 **N-1（新）**：m70 报告/注释的「#21 完整徽章 ink 实测 291」实为旧 `nonbg` 值，**新 ink 定义下实测 197**（26 项列表里写的 197 是对的，291 与 197 自相矛盾；阈值 80 仍过，不影响通过）；同处「阈值取实测 ~40–60%」实为 **30.4–48.8%**。
- **已知未闭合（不另计 M）**：`docs/PENTAX-K3II-审计文档-2026-12-17.md:31`（§0 row7 仍只写 e62 0/3）、`:281`（§10.3 仍把「CUA 实点 Playback、验证硬化 m67」列待办）；lead 已说明等 e64 后改——**e64 收尾时必须改**，否则审计文档仍有旧待办。`e64` 于 commit 后启动：commit `75019c2` 04:02:17，e64 `started_at` 04:02:23，ledger `git_at_start.head=75019c2, dirty=false` → 本轮改动不会让 e64 source_dirty。

## 1. 证据清单（本轮命令输出）

```text
git show --stat 75019c2：11 files, +233/-27（README、审计文档、入口、m66/m67报告、m68 reports、m70、tests、progress、review_v20_diff 入账）
pytest --collect-only -q -o addopts= -p no:cacheprovider → 532 tests collected in 0.18s（test_ui_realscreen 27 / matrix 10 / keylabels 5 = 42）
click logs：log1 32 + log2 17 = 49 click 行；guard=OK 49；SKIP 0；AFTER 去重页 16/16（含 pb_detail_p2）；log1/log2 before==上一 AFTER 违例 0；报告表 49 行与日志 time/key/coord/before/after 全等；AFTER sha 与当前 16 渲染页全中。
状态机反推：按 49 条 click 的键序在 RealStatusSource 重放（pb_select→pb_selectN、pb_detail→p1/p2/movie 映射后），log1/log2 的 BEFORE 与 AFTER 页均 49/49 相等。
补测关键行：select1→4WL→select0（03:54:56）；pb_detail_p1→4WR→pb_detail_p2（03:55:02）；p2→4WL→p1（03:55:05）；KEY91→KEY8F→KEY8F 回 pb_detail_movie（03:55:18–03:55:24，9d1aaa014981）。
ink 实测（max(R,G,B)>=60）：26 项与 m70 列表完全一致（如 1:226/100、9:1427/500、21:197/80、24:746/250、26:81/30）；floor/actual=30.4–48.8%（非 40–60%）。#21 全框 (338,160,385,186)：ink=197，nonbg=291 → 报告/注释 291 是 nonbg；断言 >=80 通过。
聚焦 test（正常字体）：test_status_icons_are_actually_drawn + test_wrap_label... → 2 passed in 0.28s；WINDIR 指向不存在目录单跑 wrap test → 1 skipped in 0.07s（“无 Windows 字体（fallback）；Control Panel 100px 版式未验证”）。
run_ui 日志：_analysis/refs/m68_run_ui.log / m68_run_ui2.log 各 1918 B（UTF-16LE），含 NativeCommandError / stderr WARNING 包裹文本 +「已打开虚拟界面…」；无显式 exit code（exit1 来自 job 状态，报告已写归因推断）。
e64/commit：75019c2 04:02:17；e64 started_at 2026-12-18T04:02:23+08:00，state=running，git_at_start={head:75019c2, dirty:false, source_dirty:false}，tests_target tests。
审计文档：`:16` 已写 m67前→m70 skip；`:171` 已写 m67 532/0/453.73/491.6 AV148；`:191` 已加 m67 日志行；`:96/:97` 27 条/16 图；`:149/:215` 已改 m67前→m70；`:26/:116` 已补 532 passed 0 skipped；`:34` 已改未完成状态。仍留 `:31`/`:281` 待改两句（见 §0）。
```

## 2. 新发现

- **N-1（新，低，数字笔误，建议修）**：m70 的「#21 完整徽章框实测 291」混用了旧 nonbg 口径。新 ink 定义下实测 **197**（`tests/test_ui_realscreen.py:325` 注释、`:357` 注释、`_analysis/m70_evidence_seeds.md:10`、progress `:28` 的「阈值约实测 40–60%」）。证据：`ink((338,160,385,186))=197`、`nonbg(...)=291`；同报告列表第 21 项写 `197/80` 是正确的。阈值 80 与测试通过不受影响；改注释为 197（或写 nonbg=291）即可；比例写「约 30–49%」。
- **遗留提醒（非新问题，已由 lead 声明）**：`docs/.../审计文档...:31`（row7）与 `:281`（§10.3）仍是旧待办；e64 完成后需以 e64 数字改掉，否则审计文档仍未完全自洽。其余上一轮 7 处均已真实修改（见 §1）。
- （可选）`m68_playback_clicks.md` 标题日期仍「03:34–03:39」，正文已含 03:54–03:55 补测；可改标题为 03:34–03:55，纯美观。

## 3. 已验证 OK（闭合项）

- **M-1 闭合（除已声明 2 处待 e64）**：上一轮 7 处旧断言/数字全部更新（头部 item6、§0 row1/8/10、§4 27条/16图、§6-8/6-9、§7-B、§7-D、R7、C05），文本抽查一致，无新增旧数字（`529 passed,1 skipped` 仅存于 12-17 快照语境）。
- **S-1 闭合**：17 个补测 clicks（4WL select1→0、Still p1→p2→p1、p2 首次 AFTER）；总 49/49 guard=OK、0 SKIP；16/16 AFTER 页；before/after 表-日志一致；用状态机重放 49 键序 before/after 全符；报告已改「11 键级全覆盖」「所有 before→after 与设计一致」。
- **S-2 闭合**：README:7 已「执行中 T0=03:14:10，m65–m68 已做」；入口:8 已「已启动 T0=03:14:10，m65–m68 已做」+ 推进链接；grep 无 `待 T0`/`未启动`残留。
- **S-3 闭合**：`_analysis/refs/m68_run_ui*.log` 存在并含 NativeCommandError 文本；报告 `:102` 改为「两次 background job 均报 exit1 … 归因是推断（正常关闭路径 main 应返回 0），能确认窗口已关、python 0」。
- **N-1（旧）闭合**：fallback 时 `pytest.skip` 实测 1 skipped（正常字体测试通过）；不再静默 PASS。m67 报告加 m70 后记、审计文档头部 6/§6-9/R7 同步。
- **N-3 闭合**：`m66_audit_corrections.md:5` 改「269→280 行；m66 后 HEAD 281」；实算 269/280/281 对。
- **m70**：`STATUS_INK_GUARDS` 26 项与 `STATUS_ITEMS` 对齐、26 项实测值逐项吻合；#21 全框 guard 有 197≥80 通过；collect 仍 532；测试数未变。**唯一笔误 = 291 应为 197（N-1 新）**。
- **e64**：start 在 commit 之后（04:02:17 < 04:02:23），ledger git_at_start head=75019c2 dirty=false → 当前整改未污染 e64；其收尾后需按 §0 改 row7/§10.3。
- **未复核**：全量 gate / verify / doc audit / consistency 未重跑；27-test 整文件未跑（只跑 2 条非 tmp 测试 + collect）；CUA 点击未重放（按日志+状态机模拟核）。
