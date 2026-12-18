# v22 final clean-clone（HEAD 86babac，2026-12-18 20:50–20:51 本机）

> HEAD **86babac**；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v22_final.zip` 6,711,895 B；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_v22_final`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **文件 3888 = tracked 3886 + 2**。

| clone 内命令（shim env） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **541 collected** |
| `run_ui.py --selfcheck` | 自检结果全部通过；exit 0 |
| focused（realscreen + hostparams + matrix_keys + keylabels） | **51 passed in 4.01 s**（31+5+10+5）；exit 0 |
| `sandbox_gate.py --fast` | **33.9 s**（verify_all 22.1 / verify_lv 11.1 / consistency 0.7；pytest SKIP）；exit 0 |
| `run_demo.py --fast` | exit 0 |

- 日志 `_analysis/m77_clean_clone_v22_final.txt`（gitignored）。副本在 repo 外，不参与 doc audit。
- 验证对象为 v22 收口提交 86babac；之后仅追加本 clean-clone 报告/记录（文档）。
