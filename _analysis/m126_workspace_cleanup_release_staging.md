# m126 · 工作区整理 + 一键启动 + 发布 staging（2026-12-20 22:20）

> 用户要求：① 在 pentax 目录创建一键启动脚本；② 整理文件，所有当前宾得项目文件放回 pentax 目录；③ 单独建一个发布目录（只放需发布的文件 + git 提交历史，方便之后 GitHub 发布）；暂不补 README/许可。

## 1. 一键启动脚本

- 新文件 `pentax/启动-PENTAX-K3II模拟器.bat`（commit `9ceb045`，40 行）。双击 → `cd /d %~dp0` → 自动找 Python：`%LOCALAPPDATA%\Programs\Python\Python313\python.exe` → ProgramFiles Python313 → `where python`（且 `-c "import unicorn"` 过）→ `py -3.13`。
- 默认命令 = 之前的四窗命令：`run_ui.py --realscreen --auto --float-monitor --body-window --controls-window`；额外参数透传（如 `--ui-theme forest`）。失败时 echo 退出码并 pause；缺 Python 给提示。
- 实测：`cmd /d /c "启动-PENTAX-K3II模拟器.bat --ui-info"` → ui-viewport-v1 JSON（2560×1440 / work 2560×1392 / full），exit 0。

## 2. 根目录清理（宾得相关文件 → pentax）

- 移入 `pentax/_analysis/refs/root_moved_20261220/`（gitignored）：36 项，1,191,343,439 B。
  - `_audit_cleanclone_*` 32 个（clean-clone 审计副本；docs 旧记录中的绝对路径 `F:\gfx100s-emulator\_audit_cleanclone_*` 不再存在——历史快照不回改）；
  - `_audit_tmp_code_auditor`；
  - 根目录 2 个 PENTAX md（经哈希确认与 pentax/ 内同名 tracked 文件逐字节相同：Prompt 7BA8F7…、认知基线 EEAEA1…）；
  - `.pytest_cache`、`pytest-cache-files-klkeo07q`（后者的空目录在 root 删不掉，Access denied；其副本已移除，root 剩一个空目录，0 文件）。
- 根目录剩余 = GFX100S 时代旧文件（gfx100s-emulator-main / windows_x86_64 / gfxrun / latest / synced-* / _bundle / _research / zips / GFX 报告等，未动）；`debug.log`、`logs/` 亦非宾得。
- 移动后 `pentax` git status 只有新增 bat；`_analysis/refs` 被 ignore → 工作树保持 clean（提交后）。

## 3. 发布 staging 目录 `F:\gfx100s-emulator\pentax-release`

- 构造：复制 pentax 的 `.git`（含 485 commit 历史）→ `reset --hard HEAD` → `git rm` 裁剪 → commit `74c7fd4`（`release staging：公开集裁剪…`）→ 现历史 486 commit。
- 工作树 197 tracked 文件 / 8.14 MB（+ `.git` 43.87 MB）。
  - `k3ii/` 81、`tests/` 79、`tools/` 7、`docs/` 21（8 份当前 v35–v36 文档 + 13 张 v35 图）；
  - `run_ui.py`、`run_demo.py`、`启动-PENTAX-K3II模拟器.bat`、`README.md`（旧稿，待重写）、`CHANGELOG.md`、`VERSION`、`pytest.ini`、`.gitignore`、`RELEASE_SCOPE.md`。
- 移出：`_analysis/`（3725）、`_ghidra2/3` + `_ghidra_scripts`、2 份内部交接 md、旧 docs（194 个文件）。未包含所有 gitignored 资产（p0_image.bin、boot.k3s、refs 等）。
- 验证：`pytest --collect-only -q` → **684 collected**；`run_ui.py --ui-info` OK；`tests/test_ui_hostmenu.py tests/test_ui_realscreen_menu.py` → **25 passed**。`tests/test_d_engineering.py` → 3 passed / 3 failed（缺 `_analysis` 的 doc 支撑与 immutable_assets；属裁剪后预期，README 待重写）。
- 注意：**历史未清洗**（486 commit 历史里仍含被移出内容）；无 remote/tag；README/LICENSE 未补。详见 `pentax-release/RELEASE_SCOPE.md`。

## 4. 未做 / 注意事项

- 未发布；未建 remote/tag；未改 README/LICENSE；未改产品代码/测试。
- 工作树缺少镜像/检查点 → 依赖这些资产的测试会 skip；完整复现仍需原 `_analysis/p0_image.bin` 与 `_checkpoints/boot.k3s`。
- 交互/快捷键文档未加；一键启动脚本只改 pentax 根（review 待启用）。

