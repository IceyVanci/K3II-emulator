# v24 final clean-clone（HEAD 2872bac，2026-12-19 03:17–03:18 本机）

> HEAD **2872bac**（父 21776c3）；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v24_final.zip` **7,310,620 B**；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_v24_final`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **文件 3918 = tracked 3916 + 2**（v23: 3906 = 3904+2；v24 新增 tracked 12）。

| clone 内命令（shim env；clone 自身 `_analysis/sandbox_shim`） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **572 tests collected in 1.39s**；exit 0 |
| `run_ui.py --selfcheck` | **自检结果：全部通过**（4 源 OK；字形缓存/图集行）；exit 0（3.3 s） |
| focused（realscreen 31 + hostparams 8 + hostdials 10 + window_layout 9 + panels 9 + matrix_keys 10 + keylabels 5） | **82 passed**（exit 0，5.7 s；dots 82） |
| `sandbox_gate.py --fast` | **40.0 s**（verify_all 26.8 / verify_lv 12.4 / consistency 0.7；pytest SKIP）；四项 39.9 s；exit 0 |
| `run_demo.py --fast` | exit 0（12.3 s） |

- 日志 `_analysis/m84_clean_clone_v24_final.txt`（UTF-8；`_analysis/refs/run_cleanclone_v24.py` 生成，ignored）。
- 副本在 repo 外，不参与 doc audit。验证对象 = v24.0 收口提交 2872bac；之后仅追加本报告/收口填数与 v25 WIP（不进入 v24 提交）。
- v25 WIP（keybindings/controls_widgets/controls_panel 与其测试）在 v24 提交前暂存到 `_analysis/refs/wip_v25/`；本 clean-clone 仅含 v24 提交内容（572 tests），WIP 不在内。
