# v23 final clean-clone（HEAD aeb9b14，2026-12-19 02:48–02:49 本机）

> HEAD **aeb9b14**（父 8abbe25）；`git archive --format=zip HEAD` → `_analysis/refs/clean_clone_v23_final.zip` **7,085,113 B**；解到仓库外 `F:\gfx100s-emulator\_audit_cleanclone_v23_final`，补 2 资产 `_analysis/p0_image.bin`、`_checkpoints/boot.k3s`。
> **文件 3906 = tracked 3904 + 2**（v22 clean-clone 3888 = tracked 3886 + 2；v23 新增 tracked 18）。

| clone 内命令（shim env；clone 自身 `_analysis/sandbox_shim`；TEMP 用主仓 refs/pytest_tmp_gate） | 结果 |
|---|---|
| `pytest --collect-only -q -o addopts=` | **554 tests collected in 0.21s**；exit 0 |
| `run_ui.py --selfcheck` | **自检结果：全部通过**；4 源 OK（字形缓存 hit=68/图集 721）；exit 0（3.0 s） |
| focused（realscreen 31 + hostparams 8 + hostdials 10 + matrix_keys 10 + keylabels 5） | **64 passed**（exit 0，4.9 s；dots=64） |
| `sandbox_gate.py --fast` | **33.0 s**（verify_all 21.1 / verify_lv 11.1 / consistency 0.7；pytest SKIP）；四项 32.9 s；exit 0 |
| `run_demo.py --fast` | exit 0（11.3 s） |

- 日志 `_analysis/m83_clean_clone_v23_final.txt`（UTF-8；由 `_analysis/refs/run_cleanclone_v23.py` 生成，临时 runner ignored）；原首次 UTF-16 混排日志已被本次覆盖。
- 副本在 repo 外，不参与 doc audit。验证对象 = v23 收口提交 aeb9b14；之后只追加 clean-clone 报告/记录文档。
