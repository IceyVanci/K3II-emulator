# v34.1 final clean-clone（HEAD 4cde4bd，2026-12-19 15:38–15:39 本机）

> HEAD **4cde4bd**（v34.1 用户实测两条修复）；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v341_final.zip` **9,776,880 B**；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_v341_final`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **初始 4023 = tracked 4021 + 2**。

| clone 内命令（自有 `_analysis/sandbox_shim`） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **633 tests collected in 1.80s**；exit 0（2.3 s） |
| `run_ui.py --selfcheck` | **自检结果：全部通过**；exit 0（3.0 s） |
| focused（19 UI files） | **141 passed**（exit 0，13.4 s） |
| `sandbox_gate.py --fast` | **31.1 s**（verify_all 19.6 / verify_lv 10.6 / consistency 0.8；pytest SKIP）；四项 31.0 s；exit 0 |
| `run_demo.py --fast` | exit 0（11.1 s） |

- 日志 `_analysis/m104_clean_clone_v341_final.txt`；runner `_analysis/refs/run_cleanclone_v341_final.py`（ignored）；clone 在 repo 外。
- 结论：v34.1 最终 HEAD 的 clean-clone 全过（633 tests；与 v34.0 clean clone 631/141 对比 +2 tests）。
