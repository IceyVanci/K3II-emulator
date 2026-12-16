# m58：clean-clone 复核 —— `git archive HEAD` 干净抽取可自检/过 fast gate（2026-12-17 04:37–04:38 本机）

- 目的：确认交付的 **tracked** 树（HEAD `2f89312`，m57 后）本身完整；不依赖本机未跟踪的缓存/临时物。
- 方法：`git archive --format=zip HEAD -o _analysis/refs/clean_clone_2f89312.zip` → `Expand-Archive` 到 `_analysis/refs/clean_clone_2f89312`（gitignored 临时目录）→ 只补 2 个**已文档化、gitignored**、工作必需的大文件：`_analysis/p0_image.bin`（16,838,656 B）与 `_checkpoints/boot.k3s`（859,973 B）。
  - 文件数：archive 抽取后 3783 = `git ls-files` 3781 + 2 个资产。
- 在干净副本内（cwd = clone）实测：
  - `python -u run_ui.py --selfcheck` → **4 源全 OK**，`selfcheck_exit=0`（含新标签「真机状态屏（手册字段/近似版式复刻）」；界面标注双标）。
  - `pytest tests/test_ui_realscreen.py -q -o addopts=`（shim env）→ **13 passed**（0.30 s）。
  - `python -u _analysis/sandbox_gate.py --fast` → verify_all 19.2 s、verify_lv 10.3 s、consistency 1.0 s → **四项全通过 30.6 s**，exit 0。
  - `python -u run_demo.py --fast` → exit 0。
- 结论：tracked 树 + 两个已文档化的 ignored 运行时资产（镜像 `p0_image.bin`、存档 `_checkpoints/boot.k3s`）即可复现自检/fast gate；无隐藏依赖。
- 清理：复核后删除 clean clone 目录与 zip（refs 下，临时物）；主仓 `git status --porcelain` 0。
- 入账：收口 v18.0 §4、推进 §14；临时物未入库。
