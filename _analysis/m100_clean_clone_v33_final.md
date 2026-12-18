# v33 final clean-clone（HEAD 8820985，2026-12-19 06:02–06:03 本机）

> HEAD **8820985**（v33.0 代码/测试/文档/2 截图；父 `30c0b2e`）；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v33_final.zip` **8,984,226 B**；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_v33_final`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **初始文件 4002 = tracked 4000 + 2**（v32: 3996=3994+2；v32 clean 报告+1、v33 提交新增 5 个 tracked）。

| clone 内命令（自有 `_analysis/sandbox_shim`） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **620 tests collected in 1.45s**；exit 0 |
| `run_ui.py --selfcheck` | **自检结果：全部通过**（4 源 OK）；exit 0（3.0 s） |
| focused（17 UI files） | **130 passed**（exit 0，5.7 s；dots 72+58） |
| `sandbox_gate.py --fast` | **30.2 s**（verify_all 19.3 / verify_lv 10.1 / consistency 0.7；pytest SKIP）；四项 30.1 s；exit 0 |
| `run_demo.py --fast` | exit 0（10.8 s） |

- 日志 `_analysis/m100_clean_clone_v33_final.txt`（UTF-8；`_analysis/refs/run_cleanclone_v33.py` 生成，ignored）；副本在 repo 外，不参与 doc audit。
- 验证对象 = v33.0 提交 **8820985**；此后仅为本阶段的最终旅程 smoke/最终复核文档（若只读则不改代码；最终验收报告记录在 `_analysis/m101_final_acceptance.md` 等）。
- 与 v32 clean-clone 对照：tracked 3994→4000（+6：v32 clean 报告+1、v33 新 5）；tests 619→620（+1）；focused 129→130（+1）；collect/selfcheck/fast/demo 均通过。
