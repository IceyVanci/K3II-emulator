# v31 final clean-clone（HEAD 88d117b，2026-12-19 05:34–05:35 本机）

> HEAD **88d117b**（v31.0 代码/测试/文档/3 PNG + reviewer-v30 报告；父 `d1ed931`）；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v31_final.zip` **8,746,696 B**；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_v31_final`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **初始文件 3990 = tracked 3988 + 2**（v30: 3982=3980+2；v30 clean 报告+1、v31 提交新增 7 个 tracked）。

| clone 内命令（自有 `_analysis/sandbox_shim`） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **613 tests collected in 1.36s**；exit 0 |
| `run_ui.py --selfcheck` | **自检结果：全部通过**（4 源 OK）；exit 0（2.9 s） |
| focused（17 UI files） | **123 passed**（exit 0，5.6 s；dots 72+51） |
| `sandbox_gate.py --fast` | **31.0 s**（verify_all 19.6 / verify_lv 10.6 / consistency 0.7；pytest SKIP）；四项 30.9 s；exit 0 |
| `run_demo.py --fast` | exit 0（11.1 s） |

- 日志 `_analysis/m98_clean_clone_v31_final.txt`（UTF-8；`_analysis/refs/run_cleanclone_v31.py` 生成，ignored）；副本在 repo 外，不参与 doc audit。
- 验证对象 = v31.0 提交 **88d117b**；此后 v32.0 WIP（positions 记住窗口位置 + reviewer-v30 修复）在工作树，**未进入**本 clone/提交（613 tests）。
- 与 v30 clean-clone 对照：tracked 3980→3988（+8：v30 clean 报告+1、v31 新 7）；tests 611→613（+2）；focused 121→123（+2）；collect/selfcheck/fast/demo 均通过。
