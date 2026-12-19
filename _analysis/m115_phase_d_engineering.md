> **post-D 说明（m117）**：Phase D 之后的工具加固/长稳/便携重建见 m117；当前便携 artifact zip/SHA 已更新为 43,053,315B/491efc72…/1,887 entries（D 收据本身不引便携 hash；C4 历史 e4f99069…/43,038,909 保留于 m113 历史）。

# m115 · v35.0 Phase D：工程化/发布准备（不发布）

> 2026-12-20 03:40 本机起；基线 `5ed8bf9`（Phase A 结果提交）。性质：本地工程化/只读检查/文档收敛；**未发布、未上传、未签名、无 tag、无 remote**；不改固件/镜像/检查点/引擎/旧屏像素。

## 1. 交付

- **版本/变更日志**：`VERSION` = `35.0.0`；`k3ii/__init__.py` `__version__ = "35.0.0"`（原 0.0.1）；`CHANGELOG.md` 记 v35.0 Phase B/C1/C2/C3/C4/A/D 交付、数字、哈希、负结果/未发布边界与前序 v34.2/34.1。
- **`tools/doc_guard.py`**：扫描 README/CHANGELOG/VERSION + 全部 `docs/PENTAX-K3II-*v35.0-2026-12-20.md`，拒绝占位符/回填/复核残留（具体模式见工具内 PATTERNS，不在文档重复字面）；`--json` schema `doc-guard-v1`；显式位置参数可扫任意文件；退出 1 有命中；默认还覆盖 `_analysis/m114/m115` 活跃阶段报告。
- **`tools/collect_receipts.py`**：从 gate/clean-clone 日志（UTF-8/UTF-16 BOM）自动抽取 pytest passed/skipped/warnings/seconds、collect、四项耗时、verify_all/verify_lv/consistency、AV 行、wrapper exit/elapsed/at、clean-clone HEAD/步骤 exit/秒/zip_bytes/tracked/initial；`--json|--md`；默认读 m113 final gate/clone 日志。
- **`tools/ci_local.py`**：本地分层 CI（无网络/不上传）：`docs` = doc_guard + consistency_check + m41_doc_audit；`fast` = docs + 22 UI focused + C4 5 + session；`full` = docs + 全量 pytest + verify_all + verify_lv + verify_evening + selfcheck + demo_fast；自动 PYTHONPATH shim、隔离 TEMP、`--dry-run/--list/--json/--out`、缺 p0_image 在 fast/full 明确退出 3。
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
- 正式 final gate/辅助/无字体/clean-clone/reviewer-v35-d 收据见 §4（已完成）。

## 3. 诚实边界

- Phase D 是工程化/证据整理，不改变产品行为/像素/固件；版本 35.0.0 仅宿主包元数据。
- `ci_local.py` 是本地分层脚本，不是远端 CI 服务；`release_check.py` 不是法律/安全审计；`doc_guard` 只查显式占位符，不证明文档全部正确（另有 m41_doc_audit/consistency_check/gate 收据）。
- release_check 对未指定的便携 zip 仅 skip（本地产物 ignored 不在 clean clone）；传入时校验；`--allow-dirty` 只用于开发/工具测试，正式发布前须 clean。
- clean-clone 解包不是 git 仓库：git 检查项 skip；其余检查照常。
- 发布前清单中未勾选项（用户批准/真实输入/干净机/DPI/许可补全）继续是公开发布前 blocker；本轮不发布。

## 4. 收据（阶段实测与最终收尾）

- **初轮提交**：`b11ca43`（Phase D 工程化；原误入 pytest-of-* 已 amend 清除；但 reviewer-d 复核发现仍误入 `c2probe_ok734gl1/frame.png` 与工作树 D 状态 → B1）。初轮全量 gate：**684 passed, 0 skipped, 1 warning in 370.21s**（pytest 371.0s；verify_all 19.3s；verify_lv 10.5s；consistency 0.8s；四项 401.6s；AV149；exit0 @03:52:44）；保存 `_analysis/m116_gate_v35_d_initial_b11ca43.txt`。
- **reviewer-v35-d 初轮**（`_analysis/m116_review_v35_d.md`）：**1 Blocker / 2 Major / 6 Minor / 2 Nit**；修复：B1 移除 stray PNG/debug.log/pytest-cache、.gitignore 加 c2probe_*/debug.log、HEAD 树无 junk；M1 收据写实+doc_guard 扩至 m114/m115 并加 FINAL_*/填入/回填语境+测试+文档措辞/链接；M2 collect_receipts 支持 failed/errors/多摘要/缺失日志、真实 clone 双-q 无摘要不伪造计数、测试用真实形状；Minor allow-dirty 真 warn、collect 无 cache、zip entries/testzip 校验、ci full 加 verify_evening/demo_fast、索引/清单/扫描数。
- **修订提交**：`af3240e`（amend 自 b11ca43；无 c2probe/pytest-of/debug.log 跟踪；`git status --porcelain` 空）。
- **af3240e 全量 gate**（2026-12-20 04:02:56 本机）：`_analysis/m116_gate_v35_d_af3240e.txt`：**684 passed, 0 skipped, 1 warning in 371.15s**（pytest 372.0s；verify_all 19.3s；verify_lv 10.4s；consistency 0.8s；四项 **402.5s**；AV149；exit0）。
- **reviewer-v35-d addendum**：B1 闭环；M2 代码/测试闭环；M1 指出 m115 仍有占位标记、doc_guard 需覆盖收据标记与未完成语境；无新增 Blocker/Major 级代码回归。
- **1a2db2d（续修提交）**：doc_guard 新增 FINAL 收据标记与未完成收据语境模式（具体见 PATTERNS）、坏文件测试与 docstring 更新（默认含 m114/m115）；m115 §4 写实；文档/清单/收据同步。Addendum-2 复核：**0 Blocker / 0 剩余 Major；B1、M1、M2 均闭环**；余 1 条非阻断 Minor（未来时收据措辞与守卫盲点；本轮收尾已改为完成态实据；工具模式不再追加改动）与若干 Nit。
- **最终提交 1a2db2d 全量 gate**（2026-12-20 04:11:23 本机）：`_analysis/m116_gate_v35_d_final.txt`：**684 passed, 0 skipped, 1 warning in 370.46s**（pytest 371.2s；verify_all 19.5s；verify_lv 10.4s；consistency 0.7s；四项 **401.9s**；AV149；exit0）；初轮 b11ca43 与 af3240e 日志另存 `m116_gate_v35_d_initial_b11ca43.txt` / `m116_gate_v35_d_af3240e.txt`。
- **最终辅助/无字体**（HEAD 1a2db2d）：verify_evening / selfcheck / demo --fast 全 exit0（结论全部通过；`m116_verify_d.txt` / `m116_selfcheck_d.txt` / `m116_demo_d.txt`）；无字体 **204 passed, 5 skipped in 23.13s** exit0（`m116_nofont_d.txt`；22 UI focused + C4 5 + D 6 + session 17 = 209 exec，5 skipped）。
- **最终 clean-clone**（HEAD 1a2db2d，04:12:09–04:13:20）：`_analysis/refs/clean_clone_d_final.zip` **10,720,049 B**；`_audit_cleanclone_d_final` +2 资产；**tracked 4095 / initial 4097**；collect **684（2.09s；exit0 2.5s）**；selfcheck 2.9s；focused（22 UI + C4 5 + D 6）**192 passed（23.1s）**；fast gate **31.1s**（verify_all 19.5 / verify_lv 10.8 / consistency 0.8；四项 31.1s；exit0）；demo 11.2s；全 exit0（`m116_clean_clone_v35_d_final.txt`）。
- **收尾文档提交**：把上述最终数字写入 m115/入口 §9/收口 §11/验收 Phase D/README/进度/清单/索引；`doc_guard`（11文件0命中）、`ci_local docs`、`release_check --strict`（clean HEAD）在收尾提交实跑，结果见入口 §9；tracked 在收尾仍为 4095。
- **实测工具收据**：doc_guard 扫描 11 文件命中 0；`tests/test_d_engineering.py` 6 pass；`tools/ci_local.py --layer docs` PASS 2.55s、`--layer fast` PASS 21.91s（focused 19.35s）；`release_check --allow-dirty --portable-zip ...` 预览 `ok=true, warnings=['git_clean']`（dirty 时按预期 warn），clean+strict 见收尾；collect_receipts 对真实 m113 final gate 抽 678/0/1/361.92、四项 393.5、AV149、wrapper exit0/393.6；clone 抽 HEAD70db64a、collect 678/2.17、5 步 exit/耗时（无摘要不伪造 pytest）。
- **发布边界**：未发布/未上传/未签名/无 tag/无 remote；发布前清单保持 NO-GO for public release；C3 真实输入未验、便携未在无 Python 干净机/非 Windows/未双击 bat、真实 DPI 未测、unicorn 许可文本缺口、AV149 未消除等如实列出；后续长程只做本地复测/补强直至 09:30。
