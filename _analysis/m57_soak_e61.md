# m57：soak e61 —— m56 后最终代码（1fe9a75）3 次全量（2026-12-17 04:18:12–04:35:45 本机）

- 目的：在 m56 修正 + 收口定稿提交 **1fe9a75** 之上再做一次 3× 全量稳定性；e60 是 m55 基础版（5a8564e）上的 3/3，e61 是最终版上的 3/3。
- 命令：`& $PY -u _analysis\soak\soak_pytest.py --runs 3 --out _analysis/soak/e61 --label e61-v18-final`（带 shim 环境：PYTHONPATH=sandbox_shim，TEMP=refs/pytest_tmp_gate；run 命令同 e60）。
- 分类账（`_analysis/soak/e61/soak_result.json`，**已提交**）：started 04:18:12 → finished 04:35:45；state finished；ok **3/3**；exit 0 ×3；crashes/failures/timeouts 0；tests [518,518,518]（各 517 passed, 1 skipped）；heads [1fe9a75]；git_at_end source_dirty False；**source_dirty_runs []**；av_noise 148/run（faulthandler 已知噪声，非崩）。

| run | 起 → 止 | dur | tests | 摘要 |
|---|---|---|---|---|
| 1 | 04:18:12 → 04:24:15 | 362.58 s | 518 | 517 passed, 1 skipped in 361.79 s (0:06:01) |
| 2 | 04:24:15 → 04:29:59 | 343.85 s | 518 | 517 passed, 1 skipped in 343.18 s (0:05:43) |
| 3 | 04:29:59 → 04:35:45 | 346.43 s | 518 | 517 passed, 1 skipped in 345.79 s (0:05:45) |

- durations: min 343.85 / median 346.43 / mean 350.95 / max 362.58 / total 1052.86 s。
- 结论：最终代码 3× 全量全绿；与 m56 后 `sandbox_gate`（364.82 s，04:13:33）一致；无 source dirty / 无 crash。
- 入账：收口 v18.0 §1/§4、新入口 2026-12-17 §4、README 顶部、推进 §13。
