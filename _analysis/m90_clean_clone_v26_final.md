# v26 final clean-clone（HEAD 1cff3b7，2026-12-19 04:18–04:19 本机）

> HEAD **1cff3b7**（v26.0 代码/测试/文档/8 截图；父 `4735e7d`）；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v26_final.zip` **8,201,886 B**；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_v26_final`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **文件 3947 = tracked 3945 + 2**（v25: 3932=3930+2；v26 新增 tracked 15）。

| clone 内命令（自有 `_analysis/sandbox_shim`） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **593 tests collected in 1.82s**；exit 0 |
| `run_ui.py --selfcheck` | **自检结果：全部通过**（4 源 OK）；exit 0（3.5 s） |
| focused（realscreen 31 + hostparams 10 + hostdials 10 + window_layout 9 + panels 11 + keybindings 5 + controls_widgets 4 + controls_panel 2 + matrix_keys 10 + keylabels 5 + ui_theme 3 + ui_theme_app 3） | **103 passed**（exit 0，5.9 s；dots 72+31） |
| `sandbox_gate.py --fast` | **38.1 s**（verify_all 23.3 / verify_lv 13.4 / consistency 1.3；pytest SKIP）；四项 37.9 s；exit 0 |
| `run_demo.py --fast` | exit 0（14.1 s） |

- 日志 `_analysis/m90_clean_clone_v26_final.txt`（UTF-8；`_analysis/refs/run_cleanclone_v26.py` 生成，ignored）；副本在 repo 外，不参与 doc audit。
- 验证对象 = v26.0 提交 **1cff3b7**；此后 v27.0 WIP（Control Panel 宿主联动）仅在工作树/暂存 `_analysis/refs/wip_v27/`，**未进入**本 clone/提交（593 tests）。
- 与 v25 clean-clone 对照：tracked 3930→3945（+15）；tests 585→593（+8）；focused 95→103（+8）；collect/selfcheck/fast/demo 均通过。
