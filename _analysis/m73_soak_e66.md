# m73 soak e66（复核整改后最终，HEAD 95d59f0）2026-12-18 05:39–05:58 本机

> `_analysis/soak/e66/soak_result.json`；**3/3 ok，每次 533 passed，AV 148/run，source_dirty_runs []**。

- 启动 05:39:31（HEAD 95d59f0；`git_at_start` head=95d59f0 dirty=false source_dirty=false）；run1 05:39:31→05:45:13（summary `533 passed in 341.25s`，dur 341.87）；run2 05:45:13→05:50:56（`342.83s`，dur 343.44）。
- **run3 被 goal-round 边界重置中止**：05:51:32 时环境重置，background job 被杀，`run_03.stderr.log` 仅 91,706 B/未完成（不是测试失败）；ledger 停在 state=running、runs_completed 2。
- 05:52:57 用 **`--resume --runs 1 --out _analysis/soak/e66 --label e66-v20-reviewed`** 续跑（保留 2 个 run）：run3 05:52:57→05:58:47（`533 passed in 349.46s`，dur 350.22）。
- 最终：**3/3 ok，exit 0×3，tests [533,533,533]，durations 341.87/343.44/350.22 s（mean 345.18，median 343.44，total 1035.53）；AV 148/run；source_dirty_runs []；heads [95d59f0]**。ledger `resumed=true`。
- 期间无 tracked 写；`_analysis/soak/e66` 未提交前 untracked。

## 复核整改后终检 gate（05:35–05:39）

- `_analysis/m73_gate_full_533_final2.txt`：pytest 全量 360.9s / `533 passed, 1 warning in 360.29s` / AV 148 行 / verify_all 19.2 / verify_lv 10.8 / consistency 0.6 → 四项 **391.4 s**；exit 0。
- 这是 m73 复核整改后、95d59f0 的完整门禁。**m73 首次终检 341.43 s / 372.2 s（05:00–05:04，48069b4）**同样 533 passed / AV 148。
- 复核后 normal `tests/test_ui_realscreen.py` 28 passed；无字体 25 passed,3 skipped；collect 533。
