# m69 附：v20 clean-clone（2026-12-18 04:32–04:33 本机）

> HEAD 2d31c8f；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v20.zip` 6,389,023 B → 解到 `_analysis/refs/clean_clone_v20`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`；文件 3827 = tracked 3825 + 2。

| 命令（clone 内，shim env） | 结果 |
|---|---|
| `run_ui.py --selfcheck` | 4 源全 OK，exit 0 |
| `pytest tests/test_ui_realscreen.py tests/test_ui_matrix_keys.py tests/test_ui_keylabels.py -q` | **42 passed in 3.13 s**（27+10+5） |
| `sandbox_gate.py --fast` | **32.3 s**：verify_all 20.5 / verify_lv 10.6 / consistency 1.2；pytest SKIP；exit 0 |
| `run_demo.py --fast` | exit 0 |

- 结论：v20 最终 HEAD 的 tracked 树 + 2 个既有 gitignored 资产可在干净副本复现自检/聚焦/fast gate/demo。对照：m64 v19 是 3805（36878c2）、审计 12-18 在 c6e5e58 是 3808；当前 tracked 3825+2=3827。
- 日志：`_analysis/m69_clean_clone_v20.txt`（gitignored）；zip 在 `_analysis/refs/clean_clone_v20.zip`；**副本目录已移到 `F:\gfx100s-emulator\_audit_cleanclone_v20\`**（同独立审计先例）——因为 `m41_doc_audit` 会 rglob `*.md`，副本在 repo 内时命中会翻倍（324）；移出后恢复 **162/162/0**。
