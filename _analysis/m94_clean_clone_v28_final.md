# v28 final clean-clone（HEAD edc6b50，2026-12-19 04:49–04:50 本机）

> HEAD **edc6b50**（v28.0 代码/测试/文档/3 截图；父 `c563f8b`）；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v28_final.zip` **8,516,750 B**；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_v28_final`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **初始文件 3966 = tracked 3964 + 2**（v27: 3956=3954+2；v27 clean 报告 +1 tracked，v28 提交新增 9 tracked；验证运行后 clone 内另有 141 个生成产物）。

| clone 内命令（自有 `_analysis/sandbox_shim`） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **603 tests collected in 1.88s**；exit 0 |
| `run_ui.py --selfcheck` | **自检结果：全部通过**（4 源 OK）；exit 0（3.4 s） |
| focused（31+3+10+10+9+11+5+4+2+10+5+3+3+4+3 = 113） | **113 passed**（exit 0，6.7 s；dots 72+41） |
| `sandbox_gate.py --fast` | **36.6 s**（verify_all 23.0 / verify_lv 12.5 / consistency 0.9；pytest SKIP）；四项 36.4 s；exit 0 |
| `run_demo.py --fast` | exit 0（15.3 s） |

- 日志 `_analysis/m94_clean_clone_v28_final.txt`（UTF-8；`_analysis/refs/run_cleanclone_v28.py` 生成，ignored）；副本在 repo 外，不参与 doc audit。
- 验证对象 = v28.0 提交 **edc6b50**；此后 v29.0 WIP（机身窗单面视图 + F11 + prefs body_face）在工作树，**未进入**本 clone/提交（603 tests）。
- 与 v27 clean-clone 对照：tracked 3954→3964（+10：v27 clean 报告+1、v28 新 9）；tests 596→603（+7）；focused 106→113（+7）；collect/selfcheck/fast/demo 均通过。
