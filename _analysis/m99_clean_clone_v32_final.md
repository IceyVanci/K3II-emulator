# v32 final clean-clone（HEAD 3c80a3d，2026-12-19 05:48–05:49 本机）

> HEAD **3c80a3d**（v32.0 代码/测试/文档/截图 + reviewer-v30 addendum；父 `f07577f`）；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v32_final.zip` **8,815,712 B**；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_v32_final`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **初始文件 3996 = tracked 3994 + 2**（v31: 3990=3988+2；v31 clean 报告+1、v32 提交新增 5 个 tracked）。

| clone 内命令（自有 `_analysis/sandbox_shim`） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **619 tests collected in 1.38s**；exit 0 |
| `run_ui.py --selfcheck` | **自检结果：全部通过**（4 源 OK）；exit 0（2.9 s） |
| focused（17 UI files） | **129 passed**（exit 0，5.6 s；dots 72+57） |
| `sandbox_gate.py --fast` | **30.3 s**（verify_all 19.3 / verify_lv 10.2 / consistency 0.7；pytest SKIP）；四项 30.2 s；exit 0 |
| `run_demo.py --fast` | exit 0（10.8 s） |

- 日志 `_analysis/m99_clean_clone_v32_final.txt`（UTF-8；`_analysis/refs/run_cleanclone_v32.py` 生成，ignored）；副本在 repo 外，不参与 doc audit。
- 验证对象 = v32.0 提交 **3c80a3d**；此后 v33.0 WIP（forest 主题 + 机身窗标题随面 + addendum 2 Minor 修复）在工作树，**未进入**本 clone/提交（619 tests）。
- 与 v31 clean-clone 对照：tracked 3988→3994（+6：v31 clean 报告+1、v32 新 5）；tests 613→619（+6）；focused 123→129（+6）；collect/selfcheck/fast/demo 均通过。
