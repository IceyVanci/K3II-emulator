# soak 补课第一次续跑（2026-12-15 23:28:45 起）—— run 03 因新加用例自指断言失败

> 时刻均为本机时钟（Asia/Shanghai）。账本快照：`soak_result_2026-12-15_2328_testbug.json`（41,651 B，原样归档）。
> **结论**：不是引擎崩溃、也不是旧用例回归；是 23:28 新加的 `tests/test_soak_tool.py::test_soak_ledger_is_self_consistent` 断言写错（在 soak 运行中读账本，却断言 `state == "finished"`）。

## 发生了什么

- 23:28:43 提交 `7ca6132`：soak 工具把自身账本从 `source_dirty` 中排除（`dirty_tracked_soak`）；新增 `tests/test_soak_tool.py` 5 条 → 收集 **481**。
- 23:28:45 启动 `soak_pytest.py --resume --runs 8`（接 16:xx 的 run 01/02，总计划 10）。启动时 `git: head=7ca6132 dirty=False source_dirty=False`。
- **run 03**：23:28:45 → 23:34:47（362.03 s），**exit 1**，`1 failed, 479 passed, 1 skipped in 361.17s (0:06:01)`。
  - 唯一失败：`tests/test_soak_tool.py::test_soak_ledger_is_self_consistent` → `AssertionError: assert 'running' == 'finished'`（tests\test_soak_tool.py:86）。
  - 原因：soak 运行中账本 `state=running`；用例却断言 `finished`。属新加用例的**自指/竞态断言缺陷**，与 k3ii 引擎、既有 476 用例无关。
- run 04 启动后（约 23:37:46）root 发现并 `job_kill`；run 04 没有落 run 记录（只留 `run_04.stdout.log` / `run_04.stderr.log` 残片）。
- 若不修，后续 run 仍会失败（`state=running`；且 summary 已含 run 03 的 failure）→ 必须停下修测试。

## 修复

- 把 `test_soak_ledger_is_self_consistent` 改为**结构自洽**断言，不假定 finished、不假定全绿：
  `state ∈ {planned,running,finished,interrupted}`；`runs_completed == len(runs)`；run 序号 1..n；
  `is_ok == (status == "ok")`；`summary` 的 ok / failures / crashes 与逐条一致；`tests.values` 长度 == `tests_total` 非空条数。
- 修复提交：`见 git log`（`tests/test_soak_tool.py` 单文件）。

## 处置与口径

- 本账本快照原样归档，**不再改写**（保留 run 01/02 ok + run 03 test_failure 的事实）。
- 重新开一轮干净 10 次 soak（`--runs 10`，新账本，从 23:4x 起，label `v17.1-supplement`）；结果见 `soak_result.json` 与 `REPORT-2026-12-15.md` 追记。
- **累计口径**：这次 `test_failure` **不计入 exit 0 的稳定性样本**，但作为「新加用例自指断言」的真实记录保留在此，不删除、不改写。

## run 03 失败摘录（`run_03.stdout.log`）

```
_____________________ test_soak_ledger_is_self_consistent _____________________

    def test_soak_ledger_is_self_consistent():
        data = json.loads(LEDGER.read_text(encoding="utf-8"))
        assert data["schema"] == "soak-v1"
        runs = data["runs"]
        assert data["runs_completed"] == len(runs) >= 2
>       assert data["state"] == "finished"
E       AssertionError: assert 'running' == 'finished'
E         - finished
E         + running

tests\test_soak_tool.py:86: AssertionError
1 failed, 479 passed, 1 skipped in 361.17s (0:06:01)
```
