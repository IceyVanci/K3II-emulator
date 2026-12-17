# m61 后全量终检：528 tests（2026-12-17 19:32:31–19:39:11 本机）

> m61（Detailed Still 两页，提交 `0289ce5`）之后的全量。命令 `& $PY -u _analysis\sandbox_gate.py`（不 --fast）；日志 `_analysis/m61_gate_full_528_1933.txt`。

```
  [OK  ] pytest 全量                       367.7s
         pytest 摘要：527 passed, 1 skipped, 1 warning in 366.96s (0:06:06)
  [OK  ] 严格基线 verify_all                  20.2s
  [OK  ] LV 回归 verify_lv                  10.7s
  [OK  ] 文档一致性 consistency_check           0.7s

四项检查：全部通过，总耗时 399.4 秒
```

- start 19:32:31 → 完成 **19:39:11**；exit 0；528 collected = 527 passed + 1 skipped。
- 对照：m60 后 525 → 524 passed / 367.32 s / 399.7 s；m61 增 3 条测试，耗时 366.96 s / 399.4 s。
- 基线 / LV / consistency 全绿；doc audit 0（前一步已测）；verify_evening 留待 m62 收口/下轮。
