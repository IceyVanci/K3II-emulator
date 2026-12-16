# m55 终检：全量 518 门禁 + verify_evening + 其它（2026-12-17 03:29:58–03:39:01 本机）

> 时点：m48–m55 全部改动之后、soak e60 之前。命令：`& $PY -u _analysis\sandbox_gate.py`（不 --fast；垫片入库；日志 `_analysis/m55_gate_full_518_0330.txt`）。

## 1. 全量 518（`sandbox_gate.py` → `check_all.py`）

```
  [OK  ] pytest 全量                       366.5s
         pytest 摘要：517 passed, 1 skipped, 1 warning in 365.73s (0:06:05)
  [OK  ] 严格基线 verify_all                  20.1s
  [OK  ] LV 回归 verify_lv                  10.7s
  [OK  ] 文档一致性 consistency_check           0.9s

四项检查：全部通过，总耗时 398.2 秒
```

- 起始 03:29:58 → 日志 mtime 03:36:37；exit 0。
- 518 collected = 517 passed + 1 skipped（既有按环境跳过）；1 warning = pytest cache 目录遗留 ACL。
- 与 m44/m45 后 500 的记录（509 passed, 1 skipped / 378.69 s）对照：500→**518** = m46 +10（`test_ui_matrix_keys.py`）→ 512（m48 +2）→ 513（m49 +1）→ 516（m50 +3）→ 517（m52 +1）→ 518（m53 +1）。

## 2. 同环境其余复核（03:37–03:39）

| 项 | 结果 | 证据 |
|---|---|---|
| `verify_evening.py` | **16 × [OK]，0 FAIL；结论：全部通过**（03:37:01–03:39:01） | `_analysis/m55_verify_evening_0337.txt` |
| `m41_doc_audit.py` | 162 / 162 / **0 未解释** | 03:37 |
| `run_ui.py --selfcheck` | 4 源全 OK，exit 0（状态屏 caption = m48 双标版） | 03:37 |
| `run_demo.py --fast` | exit 0 | 03:37 |
| `pytest --collect-only` | 518 collected | 03:xx |
| 冻结基线 | verify_all 绿（3,539,094 / 1,247 / 37 / 0 / Root） | gate |
| 镜像 | sha256 1B87BF35…14CFC 未变（m48 时测；本轮未改镜像） | 01:xx |

## 3. 此后的 soak（另见 e60 ledger）

- **m56 后最终复测**见 `m56_final_gate.md`：全量 518 → 517 passed, 1 skipped in 364.82 s；check_all 四项全通过 396.9 s（04:13:33）；verify_evening 16 OK（04:15:49）。本文件的 m55 后数字保留为历史时点。

- `_analysis/soak/e60/`：v18 代码（518）下 3 次全量，见 `soak_result.json` 与 §10/推进记录。
