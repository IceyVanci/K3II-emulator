# final clean-clone 620（HEAD ae065df，2026-12-19 06:19–06:20 本机）

> HEAD **ae065df**（最终验收填数 + 收尾复跑记录；父 `62c3977`，代码与 v33 收尾修订相同）；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_final_620.zip` **9,134,740 B**；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_final_620`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **初始文件 4007 = tracked 4005 + 2**（v33 时 4002=4000+2；随后 v33 收尾+验收 docs/soak截图+reviewer addendum+m101 日志/报告等新增 5 tracked）。

| clone 内命令（自有 `_analysis/sandbox_shim`） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **620 tests collected in 1.35s**；exit 0 |
| `run_ui.py --selfcheck` | **自检结果：全部通过**（4 源 OK）；exit 0（3.0 s） |
| focused（17 UI files） | **130 passed**（exit 0，5.6 s；dots 72+58） |
| `sandbox_gate.py --fast` | **30.4 s**（verify_all 19.2 / verify_lv 10.4 / consistency 0.7；pytest SKIP）；四项 30.3 s；exit 0 |
| `run_demo.py --fast` | exit 0（10.7 s） |

- 日志 `_analysis/m101_clean_clone_final.txt`（UTF-8；`_analysis/refs/run_cleanclone_final.py` 生成，ignored）；副本 `F:\gfx100s-emulator\_audit_cleanclone_final_620`。
- 最终 HEAD 的代码/test = v33 收尾修订 HEAD `62c3977`：全量 gate 620 passed / 346.98 s / 四项 377.6 s / AV 148 / exit 0（`m101_gate_full_620.txt`）；verify/selfcheck/demo exit0（`m101_*`）。
- 与 v33 clean-clone 对照：tracked 4000→4005（+5，全为收尾文档/日志/截图）；tests 620 不变；focused 130 不变；全过。
