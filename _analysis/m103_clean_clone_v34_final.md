# v34 final clean-clone（HEAD 1ae1ef8，2026-12-19 14:25–14:26 本机）

> HEAD **1ae1ef8**（v34.0 MENU 修复：hostmenu/render_menu/13 键/测试/文档/3 截图；父 `3d26ef1`）；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v34_final.zip` **9,754,523 B**；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_v34_final`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **初始文件 4018 = tracked 4016 + 2**。

| clone 内命令（自有 `_analysis/sandbox_shim`） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **631 tests collected in 1.79s**；exit 0 |
| `run_ui.py --selfcheck` | **自检结果：全部通过**（4 源 OK）；exit 0（3.2 s） |
| focused（19 UI files：含 hostmenu/menu 新 11 tests） | **141 passed**（exit 0，6.9 s；dots 72+69） |
| `sandbox_gate.py --fast` | **33.9 s**（verify_all 21.7 / verify_lv 11.2 / consistency 0.9；pytest SKIP）；四项 33.8 s；exit 0 |
| `run_demo.py --fast` | exit 0（11.4 s） |

- 日志 `_analysis/m103_clean_clone_v34_final.txt`（UTF-8；`_analysis/refs/run_cleanclone_v34.py` 生成，ignored）；副本在 repo 外。
- 验证对象 = v34.0 提交 **1ae1ef8**；与 v33 final clone（620 tests / focused 130）对照：+11 tests、+11 focused；focused 130→141；collect 620→631；collect/selfcheck/fast/demo 全过。
