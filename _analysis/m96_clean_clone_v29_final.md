# v29 final clean-clone（HEAD 40f70bd，2026-12-19 05:06–05:07 本机）

> HEAD **40f70bd**（v29.0 代码/测试/文档/4 截图；父 `ab41909`）；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v29_final.zip` **8,608,263 B**；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_v29_final`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **初始文件 3976 = tracked 3974 + 2**（v28: 3966=3964+2；v28 clean 报告 +1 tracked，v29 提交新增 9 tracked）。

| clone 内命令（自有 `_analysis/sandbox_shim`） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **607 tests collected in 1.89s**；exit 0 |
| `run_ui.py --selfcheck` | **自检结果：全部通过**（4 源 OK）；exit 0（3.5 s） |
| focused（realscreen31+panel_hostsync3+hostparams10+hostdials10+window_layout9+panels11+keybindings5+controls_widgets4+controls_panel2+matrix_keys10+keylabels5+ui_theme3+ui_theme_app3+ui_prefs4+ui_prefs_app4+body_view3 = 117） | **117 passed**（exit 0，7.0 s；dots 72+45） |
| `sandbox_gate.py --fast` | **39.7 s**（verify_all 23.2 / verify_lv 15.4 / consistency 1.0；pytest SKIP）；四项 39.5 s；exit 0 |
| `run_demo.py --fast` | exit 0（12.5 s） |

- 日志 `_analysis/m96_clean_clone_v29_final.txt`（UTF-8；`_analysis/refs/run_cleanclone_v29.py` 生成，ignored）；副本在 repo 外，不参与 doc audit。
- 验证对象 = v29.0 提交 **40f70bd**；此后 v30.0 WIP（自动整理开关/全部开/关）在工作树，**未进入**本 clone/提交（607 tests）。
- 与 v28 clean-clone 对照：tracked 3964→3974（+10：v28 clean 报告+1、v29 新 9）；tests 603→607（+4）；focused 113→117（+4）；collect/selfcheck/fast/demo 均通过。
