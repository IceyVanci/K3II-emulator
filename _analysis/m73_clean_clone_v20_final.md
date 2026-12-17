# m73 附：v20 final clean-clone（2026-12-18 06:02–06:03 本机）

> HEAD **20e85d7**（m73 复核整改 + e66 之后）；git archive --format=zip HEAD → _analysis/refs/clean_clone_v20_final.zip 6,424,596 B；解到仓库外 F:\gfx100s-emulator\_audit_cleanclone_v20_final，补 2 资产 _analysis/p0_image.bin / _checkpoints/boot.k3s。
> 文件 **3836 = tracked 3834 + 2**。

| clone 内命令（shim env） | 结果 |
|---|---|
| pytest --collect-only -q -o addopts= | 533 collected |
| run_ui.py --selfcheck | 自检结果：全部通过；exit 0 |
| focused（realscreen+matrix+keylabels） | **43 passed in 3.09 s**（28+10+5）；exit 0 |
| sandbox_gate.py --fast | **31.4 s**（verify_all 19.9 / verify_lv 10.6 / consistency 0.8；pytest SKIP）；exit 0 |
| run_demo.py --fast | exit 0 |

- 日志 _analysis/m73_clean_clone_v20_final.txt（gitignored）。副本不在 repo 内（避免 m41 doc audit 翻倍）；旧的 _audit_cleanclone_v20 仍存在但不影响 repo。
- 这是 v20 最终状态的 clean-clone 验证；上次 04:32 的 clone 是 2d31c8f（3827=3825+2）；本次 3836=3834+2。