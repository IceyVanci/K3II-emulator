# v25 final clean-clone（HEAD 6378556，2026-12-19 03:55–03:56 本机）

> HEAD **6378556**（v25.0 代码/测试/文档/截图；父 `08622d3`）；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v25_final.zip` **7,581,070 B**；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_v25_final`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **文件 3932 = tracked 3930 + 2**（v24: 3918=3916+2；v25 新增 tracked 14）。

| clone 内命令（自有 `_analysis/sandbox_shim`） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **585 tests collected in 1.76s**；exit 0 |
| `run_ui.py --selfcheck` | **自检结果：全部通过**（4 源 OK）；exit 0（3.8 s） |
| focused（realscreen 31 + hostparams 10 + hostdials 10 + window_layout 9 + panels 9 + keybindings 5 + controls_widgets 4 + controls_panel 2 + matrix_keys 10 + keylabels 5） | **95 passed**（exit 0，9.4 s；dots 72+23） |
| `sandbox_gate.py --fast` | **48.4 s**（verify_all 30.7 / verify_lv 16.6 / consistency 0.9；pytest SKIP）；四项 48.2 s；exit 0 |
| `run_demo.py --fast` | exit 0（15.7 s） |

- 日志 `_analysis/m87_clean_clone_v25_final.txt`（UTF-8；`_analysis/refs/run_cleanclone_v25.py` 生成，ignored）；副本在 repo 外，不参与 doc audit。
- 验证对象 = v25.0 提交**6378556**；v26.0 WIP 全部暂存在 `_analysis/refs/wip_v26/`，不在本 clone/提交内（585 tests）。
- 与 v24 clean-clone 对照：tracked 3916→3930（+14）；tests 572→585（+13）；focused 82→95（+13）；collect/selfcheck/fast/demo 均通过。
