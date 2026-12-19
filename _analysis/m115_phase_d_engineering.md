# m115 · v35.0 Phase D：工程化/发布准备（不发布）

> 2026-12-20 03:40 本机起；基线 `5ed8bf9`（Phase A 结果提交）。性质：本地工程化/只读检查/文档收敛；**未发布、未上传、未签名、无 tag、无 remote**；不改固件/镜像/检查点/引擎/旧屏像素。

## 1. 交付

- **版本/变更日志**：`VERSION` = `35.0.0`；`k3ii/__init__.py` `__version__ = "35.0.0"`（原 0.0.1）；`CHANGELOG.md` 记 v35.0 Phase B/C1/C2/C3/C4/A/D 交付、数字、哈希、负结果/未发布边界与前序 v34.2/34.1。
- **`tools/doc_guard.py`**：扫描 README/CHANGELOG/VERSION + 全部 `docs/PENTAX-K3II-*v35.0-2026-12-20.md`，拒绝占位符/回填/复核残留（具体模式见工具内 PATTERNS，不在文档重复字面）；`--json` schema `doc-guard-v1`；显式位置参数可扫任意文件；退出 1 有命中；默认还覆盖 `_analysis/m114/m115` 活跃阶段报告。
- **`tools/collect_receipts.py`**：从 gate/clean-clone 日志（UTF-8/UTF-16 BOM）自动抽取 pytest passed/skipped/warnings/seconds、collect、四项耗时、verify_all/verify_lv/consistency、AV 行、wrapper exit/elapsed/at、clean-clone HEAD/步骤 exit/秒/zip_bytes/tracked/initial；`--json|--md`；默认读 m113 final gate/clone 日志。
- **`tools/ci_local.py`**：本地分层 CI（无网络/不上传）：`docs` = doc_guard + consistency_check + m41_doc_audit；`fast` = docs + 22 UI focused + C4 5 + session；`full` = docs + 全量 pytest + verify_all + verify_lv + selfcheck；自动 PYTHONPATH shim、隔离 TEMP、`--dry-run/--list/--json/--out`、缺 p0_image 在 fast/full 明确退出 3。
- **`tools/release_check.py`**：只读发布前检查/证据，schema `release-readiness-v35`：版本三者一致（VERSION/k3ii/CHANGELOG）、必需文档存在、doc_guard、collect 与入口/README 数字、不可变资产 sha256/大小（p0_image 必需、boot.k3s 可选）、git 干净/分支/跟踪安全（clean-clone 非 git 目录自动 skip 不误报）、禁用跟踪字体/zip/k3s/p0_image、可选 `--portable-zip` 对照同名 manifest 校验 sha/bytes/verify_ok；`--strict` 有 blocker 退出 1；`--write-report` 写本地 JSON；不发布/不联网。
- **文档收敛**：`CHANGELOG.md`；`docs/PENTAX-K3II-发布前清单-v35.0-2026-12-20.md`（NO-GO for public release；用户未批准、C3 未验、C4 未在无 Python 干净机/非 Windows、真实 DPI、许可文本缺口、AV149 等；资产哈希/许可/检查命令/未勾选项）；`docs/PENTAX-K3II-文档索引-v35.0-2026-12-20.md`（有效入口+阶段报告+截图/数据/历史快照索引）；入口/收口/验收/README/进度 Phase D 节。
- **测试**：新 `tests/test_d_engineering.py` **6 tests**（doc_guard 默认通过+坏文件命中+好文件；collect_receipts 合成 gate/clone + UTF-16；ci_local 分层 list/dry-run + 实际 docs 层通过；版本/CHANGELOG 一致性；release_check schema/资产/计数/可选伪造 zip 必须 fail；工具静态离线无上传调用）。
- **未发布**：没有创建 tag、没有 push/remote、没有上传/签名/公开发布；便携 zip 仍在 ignored `_analysis/refs/portable_v35/`；发布前清单勾选公开发布保持未勾选。

## 2. 验证（本轮）

- collect **684**（678 + D 6）；源 def **670**；22 UI focused **181** 不变；新增 D 6。
- **实测（Phase D 工程化完成时点，2026-12-20 03:44–03:46）**：
  - `tools/doc_guard.py`（修订后含 `_analysis/m114/m115`）：扫描 11 文件、命中 0、exit0。
  - `tests/test_d_engineering.py`：6 passed（含 doc_guard 坏文件命中、collect_receipts 合成 gate/clone/UTF-16、ci_local 分层列表+dry-run+docs 实跑、版本/CHANGELOG、release_check schema/资产/计数/伪造 zip fail、工具 AST 离线）。
  - `tools/ci_local.py --layer docs --json`：ok=true，total 2.55s；doc_guard 0.05s / consistency 0.85s / doc_audit（全部 rc0）。`--layer fast`：PASS 21.91s（doc_guard/consistency/doc_audit/pytest_focused 19.35s 全 rc0）。
  - `tools/collect_receipts.py --md` 对 C4 final 真实日志：gate pytest 678 passed/0 skipped/1 warnings/361.92s、四项393.5s、AV149、wrapper exit0/393.6s；clone HEAD70db64a、collect 678/2.17s、steps collect2.6/selfcheck3.0/focused18.2/fast_gate30.8/demo_fast10.8（clone 日志无 zip/tracked 字段，显示 None；这些见收据正文）。
  - `tools/release_check.py --allow-dirty --portable-zip <本地zip> --json`（提交前预览）：ok=true、blockers=[]、warnings=[]；version/required_docs(19)/doc_guard(9→11 文件)/test_count_docs(entry=README=collect=684)/immutable_assets/git_clean(allow-dirty 预览)/tracked_artifacts_safe/portable_zip_manifest 全 pass；正式 clean+strict 结果见 §4。
  - C4/C2/C1 既有门禁保持。
- 正式 final gate/辅助/无字体/clean-clone/reviewer-v35-d 收据见 §4（最终门禁后填入）。

## 3. 诚实边界

- Phase D 是工程化/证据整理，不改变产品行为/像素/固件；版本 35.0.0 仅宿主包元数据。
- `ci_local.py` 是本地分层脚本，不是远端 CI 服务；`release_check.py` 不是法律/安全审计；`doc_guard` 只查显式占位符，不证明文档全部正确（另有 m41_doc_audit/consistency_check/gate 收据）。
- release_check 对未指定的便携 zip 仅 skip（本地产物 ignored 不在 clean clone）；传入时校验；`--allow-dirty` 只用于开发/工具测试，正式发布前须 clean。
- clean-clone 解包不是 git 仓库：git 检查项 skip；其余检查照常。
- 发布前清单中未勾选项（用户批准/真实输入/干净机/DPI/许可补全）继续是公开发布前 blocker；本轮不发布。

## 4. 收据

- **初轮提交**：`b11ca43`（Phase D 工程化；修复前曾误入 pytest-of-* 临时文件，已 amend 清除 50 个 pytest-of 文件；reviewer-v35-d 复核发现仍误入 1 个 `c2probe_ok734gl1/frame.png` 与工作树 D 状态 → B1；本轮修订将一并移除并 amend，最终 HEAD 以收尾文档为准）。
- **初轮全量 gate（HEAD `b11ca43`，2026-12-20 03:52:44 本机）**：`_analysis/m116_gate_v35_d_final.txt` 的 **684 passed, 0 skipped, 1 warning in 370.21s**（pytest 371.0s；verify_all 19.3s；verify_lv 10.5s；consistency 0.8s；四项 401.6s；AV149；exit0）。
- **reviewer-v35-d 初轮**（`_analysis/m116_review_v35_d.md`）：**1 Blocker / 2 Major / 6 Minor / 2 Nit**。
  - B1：`b11ca43` 仍误入 `c2probe_ok734gl1/frame.png` 且工作树 D；已 `git rm --cached`、删目录、`.gitignore` 加 `c2probe_*/`/`debug.log`、删除 `debug.log` 与 `pytest-cache-files-*`；修订 commit 后 `git status --porcelain` 为空（待最终收尾核验）。
  - M1：Phase D 收据未录、doc_guard 漏 m115 及未完成收据措辞；已补 m115/四文档/README/清单收据（C4/Phase A/Phase D 初轮+最终结果），doc_guard 默认覆盖 m114/m115，模式新增未完成收据语境（见 PATTERNS），入口 `--files` 误写改显式位置参数；最终收据在收尾提交录入。
  - M2：collect_receipts 对真实 clone 日志（双 -q 无摘要）不再伪造 pytest 计数；支持 failed/errors/deselected 前缀、多摘要取最后、缺失日志返回 2；tests 改真实形状并覆盖 failed/errors/多摘要/缺失；真实 m113 gate 仍抽 678/0/1/361.92、四项393.5、AV149、wrapper exit0/393.6。
  - Minor：release_check `--allow-dirty` 脏树现在 `git_clean` 真正 warn（ok=False,warn=True→status warn/记录 warnings）；collect 测试加 `-p no:cacheprovider`；便携 zip 校验加 entries 数匹配+zf.testzip；ci_local full 加 verify_evening/demo_fast；文档索引历史链接改真实文件名 `PENTAX-K3II-审计文档-2026-12-17.md`；发布前清单去掉‘预计’改实测 684/670；m115/doc_guard scanned 更新。
  - 未处理残余（如实记录，不阻断）：local CI 仍非远端 CI/非法律审计；未新增 nofont 到 ci_local full；`doc_guard` 仅显式文本模式；clean-clone 非 git 跳过 git 项；便携未在无 Python 干净机/非 Windows/未双击 bat 验证；C3 真实输入未验。
- **修订后提交**：`FINAL_HEAD`（Phase D 复核修复 amend；移除 stray probe PNG、无 pytest-of/c2probe/debug.log；工具/测试/收据/docs 更新；以 `git rev-parse --short HEAD` 与收尾文档一致为准）。
- **修订后全量 gate**：`FINAL_GATE`（见收尾文档/入口 §9 与 `_analysis/m116_gate_v35_d_final.txt` 之后最终日志）。
- **修订后辅助/无字体**：`FINAL_AUX`。
- **修订后 clean-clone**：`FINAL_CLONE`（zip/tracked/initial/collect/selfcheck/focused/fast gate/demo 全 exit0）。
- **reviewer-v35-d addendum**：`FINAL_ADDENDUM`（B1/M1/M2 闭环与 0 剩余 Blocker/Major 以 addendum 原文为准）。
