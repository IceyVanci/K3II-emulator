# v30 final clean-clone（HEAD c713583，2026-12-19 05:21–05:22 本机）

> HEAD **c713583**（v30.0 代码/测试/文档/截图；父 `6023e87`）；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v30_final.zip` **8,668,958 B**；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_v30_final`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **初始文件 3982 = tracked 3980 + 2**（v29: 3976=3974+2；v29 clean 报告 +1 tracked，v30 提交新增 5 tracked）。

| clone 内命令（自有 `_analysis/sandbox_shim`） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **611 tests collected in 1.64s**；exit 0 |
| `run_ui.py --selfcheck` | **自检结果：全部通过**（4 源 OK）；exit 0（3.0 s） |
| focused（17 UI files：window_actions3 + body_view3 + ... + controls_panel3 + prefs_app4 等） | **121 passed**（exit 0，5.7 s；dots 72+49） |
| `sandbox_gate.py --fast` | **31.8 s**（verify_all 19.4 / verify_lv 11.3 / consistency 1.0；pytest SKIP）；四项 31.7 s；exit 0 |
| `run_demo.py --fast` | exit 0（12.3 s） |

- 日志 `_analysis/m97_clean_clone_v30_final.txt`（UTF-8；`_analysis/refs/run_cleanclone_v30.py` 生成，ignored）；副本在 repo 外，不参与 doc audit。
- 验证对象 = v30.0 提交 **c713583**；此后 v31.0 WIP（Control Panel #20 JPEG 像素/品质）在工作树，**未进入**本 clone/提交（611 tests）。
- 与 v29 clean-clone 对照：tracked 3974→3980（+6：v29 clean 报告+1、v30 新 5）；tests 607→611（+4）；focused 117→121（+4）；collect/selfcheck/fast/demo 均通过。
