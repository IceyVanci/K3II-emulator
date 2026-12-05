

## M1 完成：交付封存四项全部就绪

| # | 交付物 | 状态 | 验收 |
|---|---|---|---|
| **P1** | README「能做什么 / 不能做什么」 | ✅ | 三项目标各一段，与总表一致；已补第二核止损结论 |
| **P2** | `run_demo.py` 一键复现 | ✅ | `--fast` 实测 exit=0：3,600,000 条 / 35 tick / `'Root\r\n'` / 37 设备 |
| **P3** | `_analysis/baseline.json` 机器可读基线 | ✅ | 由 `python _analysis/make_baseline.py` 生成，与 `test_run_profiles.py` 同源 |
| **P4** | 文档导航 3 跳内可达 | ✅ | 入口文档现直链：总表、v7.0、v6.0（历史）、记录、二核交接、审计报告 |

### P3 的内容（`_analysis/baseline.json`）

```json
{
  "console": "Root\r\n",
  "console_chars": 6,
  "device_writes": 1247,
  "instructions": 3539094,
  "stop_reason": "idle-wfi",
  "tcb_states": {"0": 7, "2": 2, "8": 87},
  "ticks": 0,
  "_pinned_by": "tests/test_run_profiles.py::test_p_cold_reproduces_the_frozen_baseline",
  "_source": "python _analysis/make_baseline.py"
}
```

**权威判据仍是 `tests/test_run_profiles.py`**；`baseline.json` 只是同一批数字的机器可读副本，供工具与交接使用。

### 至此 v7.0 的里程碑状态

| 里程碑 | 状态 |
|---|---|
| **M1 丙：交付封存** | ✅ **完成** |
| M2 甲：修第二核 | ⏸ 已按止损条款收束（见上一轮 M3-C） |
| M3 乙：找事件生产者 | 未开始 |
| M4 屏幕出帧 | 未达成 |

### 下一轮可选项

| # | 方向 | 说明 |
|---|---|---|
| A | M3（找事件生产者） | 按 v7.0 §5：先做「按等待掩码位数排序」，从位数最少的任务开始追溯 |
| B | 复核与加固 | 把这一整轮的模型改动（LR/intno/停机）写进独立的技术说明，便于他人复现 |
| C | 屏幕线的新角度 | 用「补描述符」的方式绕过 `+0x10 = -8`，看能否走到提交寄存器（标注为探针） |

**建议 A**：它是 v7.0 里唯一还没动过的主线，且不依赖第二核。
