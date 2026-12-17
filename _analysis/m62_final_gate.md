# m62 后全量终检：530 tests + verify_evening（2026-12-17 19:46:38–19:5x 本机）

> m62（Detailed Movies 28 项 + KEY91 切换，提交 `6902ee2`）后。日志 `_analysis/m62_gate_full_530_1947.txt`。

## 1. 全量 530（`sandbox_gate.py` 不 --fast）

```
  [OK  ] pytest 全量                       372.7s
         pytest 摘要：529 passed, 1 skipped, 1 warning in 371.90s (0:06:11)
  [OK  ] 严格基线 verify_all                  20.3s
  [OK  ] LV 回归 verify_lv                  11.0s
  [OK  ] 文档一致性 consistency_check           0.7s

四项检查：全部通过，总耗时 404.8 秒
```

- start 19:46:38 → 日志 mtime **19:53:22**；exit 0；530 collected = 529 passed + 1 skipped（既有按环境跳过）。
- 对照 m61 后 528 → 527 passed / 366.96 s / 399.4 s；m62 +2 测试 → 371.90 s / 404.8 s。

## 2. 其余复核

| 项 | 结果 | 证据 |
|---|---|---|
| `verify_evening.py` | **16×[OK]，0 FAIL；全部通过**（19:53:38–19:55:38） | `_analysis/m62_verify_evening_1954.txt` |
| `m41_doc_audit.py` | 162 / 162 / 0 未解释（19:45 已测） | 前一步 |
| `run_ui.py --selfcheck` | **4 源 OK**（19:55:4x；m59 后标签；m60-62 未改 selfcheck 源列表） | 收尾复测 |
| `run_demo.py --fast` | **exit 0**（19:55:4x） | 收尾复测 |
| `consistency_check` | 一致（入口/README 530） | fast/ gate |
| 基线 / 镜像 | verify_all 绿；镜像未改 | gate |

- 收尾：v19.0 收口文档、soak e62、clean-clone、最终复测见后续报告。
