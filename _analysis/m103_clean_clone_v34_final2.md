# v34 最终 clean-clone（HEAD 135ee36，2026-12-19 14:47–14:49 本机）

> HEAD **135ee36**（v34.0 收尾修订 + 复核后最终 gate/verify 收据；含 reviewer addendum；父 043bf18）；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v34_final2.zip` **9,764,574 B**；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_v34_final2`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **初始文件 4020 = tracked 4018 + 2**。

| clone 内命令（自有 `_analysis/sandbox_shim`） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **631 tests collected in 1.85s**；exit 0（2.4 s） |
| `run_ui.py --selfcheck` | **自检结果：全部通过**（4 源 OK）；exit 0（3.0 s） |
| focused（19 UI files：含 hostmenu/menu 新 11 tests） | **141 passed**（exit 0，17.0 s；dots 72+69） |
| `sandbox_gate.py --fast` | **39.8 s**（verify_all 25.7 / verify_lv 13.2 / consistency 0.8；pytest SKIP）；四项 39.7 s；exit 0 |
| `run_demo.py --fast` | exit 0（14.0 s） |

- 日志 `_analysis/m103_clean_clone_v34_final2.txt`（UTF-8；ignored runner `_analysis/refs/run_cleanclone_v34_final2.py`）；clone 在 repo 外。
- 本轮 final2 clone 在 **复核后最终 gate 通过的 HEAD**（135ee36）上复验：collect/selfcheck/focused/fast/demo 全 exit0；对照首轮 clone（1ae1ef8 前收尾修：zip 9,754,523 B / tracked 4016 / collect631 / focused141 / fast33.9 s）结论一致。
