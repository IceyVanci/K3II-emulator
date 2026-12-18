# v21 final clean-clone（HEAD 94e0df5，2026-12-18 20:05–20:06 本机）

> `git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v21_final.zip` 6,606,133 B；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_v21_final`；补 2 个 gitignored 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **文件 3879 = tracked 3877 + 2**。

| clone 内命令（shim env） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **536 tests collected** |
| `run_ui.py --selfcheck` | 自检结果全部通过；exit 0 |
| focused（test_ui_realscreen + matrix_keys + keylabels） | **46 passed in 3.63 s**（31+10+5）；exit 0 |
| `sandbox_gate.py --fast` | **34.7 s**（verify_all 22.2 / verify_lv 11.9 / consistency 0.7；pytest SKIP）；exit 0 |
| `run_demo.py --fast` | exit 0 |

- 日志 `_analysis/m76_clean_clone_v21_final.txt`（gitignored）；副本在仓库外，不参与 m41 doc audit。
- 本 clean-clone 验证的是 v21 收口提交 `94e0df5`；之后仅追加 clean-clone 报告/记录（文档）。
