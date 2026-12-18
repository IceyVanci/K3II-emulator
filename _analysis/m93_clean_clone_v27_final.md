# v27 final clean-clone（HEAD 5d9cbcc，2026-12-19 04:33–04:34 本机）

> HEAD **5d9cbcc**（v27.0 代码/测试/文档/4 动态 PNG；父 `f6c3314`）；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v27_final.zip` **8,291,249 B**；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_v27_final`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **初始文件 3956 = tracked 3954 + 2**（v26: 3947=3945+2；v26 的 clean-clone 报告提交 +1 tracked，v27 提交新增 8 tracked；验证运行后 clone 目录另生成 __pycache__/测试输出等 138 个运行产物，不计入初始副本）。

| clone 内命令（自有 `_analysis/sandbox_shim`） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **596 tests collected in 1.83s**；exit 0 |
| `run_ui.py --selfcheck` | **自检结果：全部通过**（4 源 OK）；exit 0（3.5 s） |
| focused（realscreen31 + panel_hostsync3 + hostparams10 + hostdials10 + window_layout9 + panels11 + keybindings5 + controls_widgets4 + controls_panel2 + matrix_keys10 + keylabels5 + ui_theme3 + ui_theme_app3） | **106 passed**（exit 0，6.4 s；dots 72+34） |
| `sandbox_gate.py --fast` | **40.0 s**（verify_all 24.0 / verify_lv 14.9 / consistency 0.9；pytest SKIP）；四项 39.8 s；exit 0 |
| `run_demo.py --fast` | exit 0（13.6 s） |

- 日志 `_analysis/m93_clean_clone_v27_final.txt`（UTF-8；`_analysis/refs/run_cleanclone_v27.py` 生成，ignored）；副本在 repo 外，不参与 doc audit。
- 验证对象 = v27.0 提交 **5d9cbcc**；此后 v28.0 WIP（宿主窗口偏好 JSON）在工作树，**未进入**本 clone/提交（596 tests）。
- 与 v26 clean-clone 对照：tracked 3946→3954（+8）；tests 593→596（+3）；focused 103→106（+3）；collect/selfcheck/fast/demo 均通过。
