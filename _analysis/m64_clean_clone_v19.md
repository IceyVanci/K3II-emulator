# m64：v19 clean-clone 复核（`git archive HEAD`；HEAD 36878c2；2026-12-17 19:58–19:59:42 本机）

- 目的：确认 v19.0 收口时段的 **tracked 树**完整可复现，不依赖本机未跟踪的缓存/临时物。
- 方法：`git archive --format=zip HEAD -o _analysis/refs/clean_clone_v19.zip`（HEAD `36878c2`，m62 终检后）→ 解压到 `_analysis/refs/clean_clone_v19`（gitignored 临时）→ 只补 2 个已文档化、gitignored 运行时资产：`_analysis/p0_image.bin`（16,838,656 B）、`_checkpoints/boot.k3s`（859,973 B）。
- 文件数：**3805** = `git ls-files` **3803** + 2 资产（v18.0 m58 时为 3781+2=3783；v19 新增 22 tracked：4 个设计/报告 md、Playback 预览/图、scripts、docs 等）。
- 副本内实测（cwd=clone）：
  - `run_ui.py --selfcheck` → **4 源全 OK**，`selfcheck_exit=0`；
  - `pytest tests/test_ui_realscreen.py tests/test_ui_matrix_keys.py tests/test_ui_keylabels.py -q -o addopts=`（clone 内自带 shim env）→ **40 passed**（2.93 s；realscreen 25 + matrix 10 + keylabels 5）；
  - `sandbox_gate.py --fast` → verify_all 23.7 s、verify_lv 12.0 s、consistency 1.2 s → **四项全通过 36.8 s**，`gate_exit=0`；
  - `run_demo.py --fast` → exit 0。
- 结论：tracked 树 + 2 个文档化的 ignored 资产即可复现 v19 自检/聚焦测试/fast gate/演示；无隐藏依赖。
- 清理：clone 目录与 zip 已删除（均 refs 下临时物）；主仓 clean。
- 说明：复核在 soak e62 运行期间执行（clone 在 refs，不改主仓工作树；soak e62 的 source_dirty 判定仍看主仓，见 e62 ledger）。
