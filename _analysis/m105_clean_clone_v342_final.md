# v34.2 final clean-clone（HEAD 0cfc7f9，2026-12-19 23:50–23:51 本机）

> HEAD **0cfc7f9**（v34.2 + reviewer 收尾 saved_sched）；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v342_final.zip` **9,790,812 B**；解到 `F:\gfx100s-emulator\_audit_cleanclone_v342_final`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **初始 4027 = tracked 4025 + 2**。

| clone 内命令（自有 `_analysis/sandbox_shim`） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **634 tests collected in 1.64s**；exit0（2.1 s） |
| `run_ui.py --selfcheck` | **全部通过**；exit0（3.1 s） |
| focused（19 UI files） | **142 passed**（16.0 s） |
| `sandbox_gate.py --fast` | **33.4 s**（verify_all 21.3 / verify_lv 11.3 / consistency 0.7；四项 33.3s）；exit0 |
| `run_demo.py --fast` | exit0（12.0 s） |

- 日志 `_analysis/m105_clean_clone_v342_final.txt`；runner `_analysis/refs/run_cleanclone_v342_final.py`（ignored）；clone 在 repo 外。
- 结论：v34.2 最终 HEAD 的 clean-clone 全过（634 tests / focused 142）。
