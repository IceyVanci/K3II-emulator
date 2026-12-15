# e56 soak session 归档（2026-12-16 02:12:46 起）—— run 01 test_failure：跑动中改源码的竞态

> 时刻本机时钟。账本：`_analysis/soak/e56/soak_result.json`（state=running、runs_completed=1 时归档；之后 `taskkill /F /T` 停掉 run 02）。
> **结论：不是 E56 代码错，也不是旧用例回归** —— run 01 的 pytest 进程在 02:12:46 启动（收集到旧测试）；root 在 02:14–02:15 把 `run_ui.py` 的 `_close_session` 改成 `hard_exit_if_thread_alive(session)`（E57 可选加固，`3c8bcc4`）。旧版 `tests/test_soak_tool.py::test_exit_path_guards_still_wired` 在运行期读 `run_ui.py` 文本并断言 `thread_alive_after_close` / `os._exit(0)` 仍在 → 读到已改的新文本 → AssertionError。
> 属「soak 期间改源码」的竞态；02:20:03 停掉，重开 `e57` 干净账本（`--runs 3`）。**不计入 exit 0 样本。**

## 事实

- 会话：`--runs 3 --out _analysis/soak/e56 --label e56-postfix`，02:12:46 起，HEAD `e56360b`（E56）。
- run 01：02:12:46 → 02:18:32（342.7 s），exit 1，`1 failed, 483 passed, 1 skipped`（485 收集）。
  - 唯一失败：`tests/test_soak_tool.py::test_exit_path_guards_still_wired`（旧断言读到了 E57 后的 `run_ui.py`）。
  - `source_dirty_start=False`, `source_dirty_end=False`（E57 已提交）。
- run 02 于 02:18:32 开始（E57 后，490 收集）；02:20:03 被 `taskkill /F /T /PID 12548` 终止；无 run 记录。
- 处置：本目录账本 + 日志归档（不删除）；重开 `e57` 账本。

## 教训

- 「soak 期间改源码/文本」即使已提交，也可能撞上「进程启动时收集的是旧测试、运行期读的是新文件」。**soak 期间不要改被测试读的源码/文本**；要改就等本次 soak 完。
