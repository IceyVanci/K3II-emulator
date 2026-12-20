# 发布 staging 说明（2026-12-20）

> 本目录 = PENTAX K-3 II 固件模拟器（宿主演示路线）的**公开发布 staging 仓库**。
> 未发布、无 remote、无 tag；README 于 2026-12-20 换成新稿；LICENSE 等其余发布文件仍待补。

## 本目录是什么

- 完整 **git 历史**：从 2026-12-05 初始快照到 2026-12-20（含 v36.0 计划 v1.2、一键启动脚本与 m126），共 486 个 commit + 本 staging 提交 = 487。
- 精简后的**当前工作树**：只放发布所需（见下），其余留在主仓 `pentax/`。
- 从 `pentax` 主仓复制 `.git` 后 reset，再 `git rm` 裁剪并提交（`release staging` commit；父 = main `c6851e7`）。

## 包含（约 200 文件）

- `k3ii/`（81）：模拟器 + 宿主演示 UI 源码；`tests/`（79）：684 collected；`tools/`（7）。
- `docs/`（21）：8 份当前文档（v35.0 的入口/收口/最终验收/自主推进/发布前清单/文档索引；v35.0 与 v36.0 长期计划）+ 13 张 v35 截图。
- `run_ui.py`、`run_demo.py`、`启动-PENTAX-K3II模拟器.bat`、`README.md`（2026-12-20 新稿，替换原 98KB 旧稿）、`CHANGELOG.md`、`VERSION`、`pytest.ini`、`.gitignore`。

## 未包含（仍在主仓 `pentax/`；历史里仍有）

- `_analysis/`（3725 份内部研究/长稳/探针报告与数据）；`_ghidra2/`、`_ghidra3/`、`_ghidra_scripts/`。
- `PENTAX-模拟器-新对话启动Prompt.md`、`PENTAX-模拟器-项目认知基线.md`（内部交接）。
- `docs/` 中 194 个旧版本/历史文档与未引用截图。
- 所有 gitignored 资产：`_analysis/p0_image.bin`（16.8MB 固件镜像）、`_checkpoints/boot.k3s`、`_analysis/refs/`（便携包、soak 数据、clean-clone audit、临时探针）。

## 注意

- **历史没有清洗**：487 个 commit 里仍能看到被移出工作树的内容（按要求「包括 git 提交历史」）。若要在 GitHub 彻底隐藏，需用 `git filter-repo` 重写（未做）。
- **无固件镜像/检查点**（不能随公开仓库分发）：`run_ui.py` 需要 `_analysis/p0_image.bin`（必需）、`_checkpoints/boot.k3s`（可选）才完整运行；`run_ui.py --ui-info` 无需资产可跑。
- 无资产时：`pytest --collect-only` 仍 684；依赖镜像/检查点的测试会 skip（部分检查类测试会因缺 `_analysis` 证据/资产而失败，属预期）。
- **待办（未做）**：LICENSE / 第三方许可、remote 添加与首次 push、tag/release、发布前验证与用户批准。

