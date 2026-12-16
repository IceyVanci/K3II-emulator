# m56 后终检：全量 518 复测 + verify_evening + 其它（2026-12-17 04:06:56–04:15:49 本机）

> m56 修正（`d983cfb`，04:06）之后的最终复测。命令 `& $PY -u _analysis\sandbox_gate.py`（不 --fast），日志 `_analysis/m56_gate_full_518_0407.txt`。

## 1. 全量 518（m56 后最终）

```
  [OK  ] pytest 全量                       365.5s
         pytest 摘要：517 passed, 1 skipped, 1 warning in 364.82s (0:06:04)
  [OK  ] 严格基线 verify_all                  20.0s
  [OK  ] LV 回归 verify_lv                  10.6s
  [OK  ] 文档一致性 consistency_check           0.7s

四项检查：全部通过，总耗时 396.9 秒
```

- 起始 04:06:56 → 日志 mtime **04:13:33**；exit 0。
- 与 m55 后（365.73 s / 398.2 s）一致；518 = 517 passed + 1 skipped（既有按环境跳过）。

## 2. 其余复核（04:14–04:15）

| 项 | 结果 | 证据 |
|---|---|---|
| `verify_evening.py` | **16×[OK]，0 FAIL；结论：全部通过**（04:14:0x–04:15:49） | `_analysis/m56_verify_evening_0414.txt` |
| `m41_doc_audit.py` | 162 / 162 / **0 未解释** | 04:14 |
| `run_ui.py --selfcheck` | 4 源全 OK（含新标签「真机状态屏（手册字段/近似版式复刻）」）；exit 0 | 04:14 |
| `run_demo.py --fast` | exit 0 | 04:14 |
| `pytest --collect-only` | 518 collected | 04:14 |
| `sandbox_gate.py --fast` | 31.6 s 四绿（04:03:5x，m56 后） | 推进 §11 |
| 基线 / 镜像 | verify_all 绿（3,539,094 / 1,247 / 37 / 0 / Root）；镜像未改 | gate |

## 3. 说明

- 本轮 m56 修改为口径/测试/文档 + 三处像素级微调（Live View 竖线右移 6px；Panel 字体回退守护；无功能逻辑改变）；soak e60 是在 m55 基础版（5a8564e）上的 3/3；m56 后以本全量 518 复测为准。
- README 顶部/§0.5.2、新入口 2026-12-17、收口 v18.0、推进记录 §12 均已按本结果更新。
