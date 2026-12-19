> **post-D 说明（m117）**：本报告的 43,038,909B/SHA e4f99069…/1,882 entries 为 C4 最终历史状态；之后 post-D 加固重建当前 artifact 为 43,053,315B/SHA 491efc72…/1,887 entries，详见 `_analysis/m117_post_d_hardening_soak.md`。

# m113 · v35.0 Phase C4：便携打包评估（离线 CPython+Tk 目录/zip）+ UI soak（30/90/300s）+ 工具脚本

> 2026-12-20 02:52 本机起；最终便携重建 03:18、C4 soak 02:55–03:04；基线 `a36dc45`（Phase C2 最终收据）。性质：工具/评估/长稳；不改固件/镜像/检查点/引擎/示意屏像素；**未发布、未上传、未签名**；`_analysis/refs/portable_v35/` 为 ignored 本地产物。

## 1. 交付

- `tools/ui_soak.py`：真实 `run_ui.py --realscreen --auto ...` 四窗 soak 工具（stdlib+ctypes Win32；不依赖 psutil/PyInstaller）；`--self-test`/`--dry-run`/`--panels`/`--sim-workarea`/`--ui-scale`；`ui-soak-v1` JSON + CSV + run_ui log。
- `tools/build_portable.py`：离线便携构建评估（完整 CPython+Tk 目录 + zip；非 PyInstaller、非 embeddable）；`--check-only` 计划、`--no-checkpoint`、`--verify`（便携 Python 自验）、`--replace`；生成 `PORTABLE_MANIFEST.json`、`PORTABLE_README.txt`、`run_portable.bat`。
- `tests/test_c4_tooling.py` **4 tests**：soak self-test/dry-run、summarize 失败路径（bounds 变化/出工作区/auto 不足/进程死）、便携 check-only 计划/必需资产/排除项、`pythonw.exe` 无控制台 `--ui-info`（rc0）与非法 scale（rc2）。
- `run_ui.py` stdout/stderr guard：`pythonw.exe`/无控制台时 `sys.stdout is None` 不再因 `reconfigure` 崩溃（C4 修复；测试覆盖）。
- `docs/images/k3ii-v35-c4-portable-compact-s125.png`：便携目录内 `python.exe -B run_ui.py --realscreen --sim-workarea 1366x728 --ui-scale 1.25 --screenshot ...` 产出的 1034×672 客户区 PNG（便携包真实 UI 验证）。

## 2. 便携打包评估（不发布）

### 2.1 结论

- **PyInstaller 未安装**（`find_spec → None`），未安装/未联网下载；**不能声称可构建 PyInstaller 包**。
- 立即可行路线：离线**完整 CPython 3.13.12 64-bit + Tcl/Tk + 仅 unicorn/Pillow 第三方** 的目录 + zip；独立 python.exe 从自身前缀加载，不依赖宿主 site-packages/PYTHONPATH。本机已实际构建并验证（非仅估算）。
- 运行期第三方只有 unicorn 2.1.4（57.4 MiB）与 Pillow 12.1.1（15.1 MiB）；无 capstone/psutil/pywin32 运行期依赖。
- 资产：`_analysis/p0_image.bin`（16,838,656 B）**必需**；`_checkpoints/boot.k3s`（859,973 B）**可选**（缺失 cold 状态屏）；本包二者都带（`boot.k3s` 单个，不带旧检查点）。
- **不含 Windows 字体**（许可；系统字体微软雅黑/Segoe/Arial 缺失时走既有回退）；非 Windows 不支持（PIL 字体/路径为 Windows 设计）；未打包 fonts。

### 2.2 实测体积/内容（最终构建 2026-12-20 02:54 +08）

- 目录（构建后清理验证产物；无运行污染）：`_analysis/refs/portable_v35/PENTAX-K3II-v35.0-portable/`；manifest 前 **1,881 文件 / 130,580,267 B**；写入 `PORTABLE_MANIFEST.json`（24,784 B）后 **1,882 文件 / 130,605,051 B（≈124.55 MiB）**。plan 估算 1,878 文件 / 130,578,184 B（差 3 个是 README/bat/第三方 notices）。
- zip（最终构建，2026-12-20 03:18 +08）：`_analysis/refs/portable_v35/PENTAX-K3II-v35.0-portable.zip`；**43,038,909 B（≈41.05 MiB）**；SHA-256 **`e4f99069f672501b09c4a3873cef3094d1a4a396520fea067e964276f2885765`**；**1,882 entries**（含 manifest；`_analysis` 只有 p0_image.bin，无 selfcheck/运行产物）；同名 `.zip.manifest.json`。
- 计划分组（plan）：python_launcher 7 / 6.3 MiB（python.exe/pythonw.exe/python313.dll/python3.dll/vcruntime×2/LICENSE.txt）；DLLs 43 / 14.4 MiB；tcl 1,027 / 5.3 MiB；stdlib 550 / 9.6 MiB（含 tkinter，排除 test/idlelib/turtledemo/ensurepip/venv/lib2to3/pydoc_data 及 site-packages）；runtime_third_party 164 / 71.0 MiB（unicorn、unicorn-2.1.4.dist-info、PIL、pillow-12.1.1.dist-info）；project_code 85 / 1.0 MiB（run_ui.py/run_demo.py/k3ii/tools）；asset_image_required 1 / 16.1 MiB；asset_checkpoint_optional 1 / 0.8 MiB。
- 许可元数据（来自已安装 dist-info `METADATA`，非法律意见）：unicorn `License: BSD License`；Pillow `License-Expression: MIT-CMU`（含 `licenses/LICENSE` 78KB）；CPython `LICENSE.txt` 随包；Tcl/Tk 自带目录文件；Windows 字体未分发。`PORTABLE_THIRD_PARTY_NOTICES.txt` 记录：**unicorn 已安装 wheel 未附独立 license 文本**（仅 METADATA 声明 BSD），再分发前须补齐上游全文；本包不发布。
- 未收：repo docs/tests/_analysis refs/_ghidra/_research、Stdlib tests、其余 site-packages、多检查点、字体、PyInstaller 单文件 exe。

### 2.3 实证

- 构建命令：`tools/build_portable.py --out ... --zip ... --verify --replace` → exit0；`verify_ok=true`；内置 `verified_commands` **三条** rc0（`-sE -B`：import 版本、`--ui-info`、`--selfcheck`）；验证后自动清理 `_analysis/frame_selfcheck_*.png` 再统计/manifest/zip（zip 内无验证产物）。
- 便携环境隔离运行：默认命令带 `-sE -B`（忽略 user-site 与 PYTHONPATH）且 cwd=包目录；`python.exe -sE -B -c "import sys,unicorn,PIL,tkinter; ..."` rc0，输出自身 prefix 与 `2.1.4 12.1.1`。zip 解包后故意设 `PYTHONPATH=C:\nonexistent_poison_path` 并清空其它环境，`-sE -B --ui-info`/`--selfcheck`/`--screenshot` 仍 rc0 全过（`_analysis/refs/portable_extracted_selfcheck.txt`）。
- 便携 `--ui-info`：rc0，win32 工作区 2560×1392；带 `--sim-workarea 1366x728 --ui-scale 1.25` → compact/fit 1034×672/simulated true/effective 1.25。
- 便携 `--selfcheck`：rc0，四源采集与全部通过（日志 `_analysis/refs/portable_selfcheck_v35.txt`）。
- **zip 解包独立验证**：`Expand-Archive` 到新目录后清空 PYTHONPATH，解包目录 `python.exe -B run_ui.py --ui-info --sim-workarea 1366x728 --ui-scale 1.25` rc0（simulated/compact/effective1.25）；`--selfcheck` rc0 全部通过（`_analysis/refs/portable_extracted_selfcheck.txt`）；验证后删除临时解包目录，保留 zip/构建目录。
- 便携真实 UI 截图：`--realscreen --sim-workarea 1366x728 --ui-scale 1.25 --screenshot` rc0，1034×672 客户区 PNG（`docs/images/k3ii-v35-c4-portable-compact-s125.png`），可见紧凑滚动条/放大字体，无裁切错误。
- 便携 `pythonw`/None guard（reviewer M1 后强化）：`tests/test_c4_tooling.py` 用 **DETACHED_PROCESS|CREATE_NO_WINDOW 且不重定向 stdio 的真实 pythonw** 包装器，记录到 `sys.stdout is None` 与 `sys.stderr is None` 均为 True，再 runpy `run_ui --ui-info` rc0、`main([--ui-scale 9])` rc2；旧测试 `capture_output` 是管道不能触发 None，已替换。
- **安全（reviewer M3 后）**：`--replace` 仅允许删除带 `PORTABLE_MANIFEST.json(schema=portable-build-v1)` 的旧构建或空目录；拒绝 project 根/其父/盘符根 `--out`；拒绝覆盖无同名工具 manifest 的既有 zip；拒绝 `--zip` 位于 `--out` 内；zip 先写 `.tmp` 再 `os.replace`；`--check-only` 缺 p0_image 明确报错（测试覆盖）。
- **未验/边界**：未双击 `run_portable.bat` 验证交互起窗（脚本与 pythonw 路径已静态检查；pythonw None guard 已真实验证）；未在无 Python 的干净 Windows 机器/干净系统镜像上测（本机仍安装 Python，但便携目录与 zip 解包目录 prefix/versions/selfcheck 均证明使用包内解释器；PYTHONPATH 清空）；未签名/未上传/未发布；无 exe 单文件。

## 3. UI soak（真实 run_ui，四窗，--auto）

### 3.1 方法

- 命令：`tools/ui_soak.py --seconds N --interval 5 --settle 3 --panels --auto --tag autoN --out _analysis/soak_v35/ui_soak_N`
- 实际启动：`python.exe -u run_ui.py --realscreen --ui-theme origin --auto --float-monitor --body-window --controls-window`（非测试桩；真实 Tk/引擎/检查点）。
- 采样：Win32 `EnumWindows/GetWindowRect`（仅本进程可见 TkTopLevel，包含不可见 resize border，故比 CUA 可见 bounds 略大）、`GetProcessMemoryInfo`（WorkingSet/PrivateUsage/Peak）、`GetProcessTimes`（kernel/user CPU）、`GetProcessHandleCount`、`GetGuiResources`（GDI/USER）、`_analysis/frame*.png` mtime+size+sha256；5s 一次；settle 3s；结束 `WM_CLOSE` 关闭。
- **auto 判定**：`--auto` 每 1.5s `session.run(100_000)` 后写回屏幕 PNG；示意屏 PNG 视觉字节不变但 mtime 更新。首次 30s 仅比较 sha 误报 `auto_updates=0`（已保留在 `ui_soak_30_initial_metric.*`）；修正为 mtime/hash 变化并按采样点统计连续写盘（加固后 `auto_update_samples` ≥ max(2, 样本数−1)，最多容忍 1 个边界未命中；实测 6/6、18/18、60/60）。
- 边界：不合成输入、不点菜单（C3 CUA 前台被拒不绕过，m112）；soak 证明自动帧持续/四窗稳定/资源趋势，不证明菜单真实点击可操作；GDI/USER 数值含 Tk 子窗，未做泄漏判定阈值以外的长期外推。
- **reviewer-v35-c4 修复**：M2：window_counts 保留空窗采样，任一采样窗数≠期望即 fail；`alive` 中途死亡/单个存活采样 metrics 缺失也 fail；auto 阈值 `max(2,N-1)`（允许最多 1 个边界未命中），30/90/300 原样本用加固 summarize 复算仍全 PASS（6/6、18/18、60/60；window_counts 全 4）。M3 安全见 §2.3。Minor：首轮 metric 旧 schema 保留说明；soak 产物 12 个已入库（非 ignored）；`--check-only`/隔离/许可缺口已修或记录。

### 3.2 结果

| soak | 采样 | 四窗 | bounds 稳定/在 work 内 | auto 采样命中 | WorkingSet 首→末/最大 MiB | Private 首→末/最大 MiB | CPU Δs | 句柄/GDI 峰 | 判定 |
|---|---|---|---|---|---|---|---|---|---|
| 30s | 6 | 4×6 | 是/是 | 6/6（updates 6） | 193.24→194.22 / 194.63 | 165.98→166.98 / 167.29 | 1.55 | H494 / G206 | **PASS** |
| 90s | 18 | 4×18 | 是/是 | 18/18（updates 18） | 193.54→194.82 / 194.99 | 166.81→167.33 / 167.62 | 6.41 | H494 / G207 | **PASS** |
| 300s | 60 | 4×60 | 是/是 | 60/60（updates 60） | 193.09→194.82 / 194.86 | 165.86→167.09 / 167.27 | 20.17 | H494 / G210 | **PASS** |

- 四窗 GetWindowRect（含不可见 resize border；稳定）：main `[8,8,1050,1332]`、float `[1061,7,529,447]`、body `[1061,668,804,319]`、controls `[1579,7,601,665]`。全部落在 work 2560×1392 内；无叠/可见 CUA bounds 见 m111 §3.2（main 15,8,1036×1325；float 1068,7,515×440；controls 1586,7,587×658；body 1068,668,790×312）。
- auto 日志（`.log`）仅一条 unicorn 寄存器 warning + 已打开界面；进程全程存活；CPU 每 30s 约 +1.5–2.0s（auto 100k 步+抓帧），内存 ~194–195MiB 平台期，句柄/GDI 未见持续增长。
- 初轮 30s 失败记录：`auto_updates=0` 仅因度量只看内容 hash；非产品故障；修正度量后同一真实行为连续观察 6/6、18/18、60/60。`_analysis/soak_v35/ui_soak_30_initial_metric.*` 是旧度量（缺 `auto_update_samples` 字段）的历史失败样本，非最终通过收据；30/90/300 三份最终产物生成于 summarize 加固前，但用加固后函数对原样本复算均 PASS。
- 加固 summarize 后未重跑 30/90/300s（仅判定逻辑加固，样本数据全满足；重跑会写新时间戳/无意义）；soak 数据/CSV/JSON 已入库 `_analysis/soak_v35/`（12 文件，非 ignored）。

## 4. 诚实边界/未做

- C3 真实系统点击/滚轮本会话未验（CUA `FOREGROUND_DENIED`，未绕过，m112）；soak 不做菜单交互；不能写「真实输入 smoke 通过」。
- 便携包未发布/未上传/未签名；未在无 Python 干净机/非 Windows/ARM 验证；`pythonw` 只验证 `--ui-info` 路径，未验证双击 bat 后交互关闭；Pillow 系统字体缺失回退未在无字体机单独测（既有 nofont focused 套件另证 UI 回退）；`run_demo` 不在便携验收主路径。zip 解包目录已实测 selfcheck/ui-info，但仍在已安装 Python 的同一主机、同一 Windows。
- Soak 仅本机 96DPI 单屏 2560×1440/work2560×1392、origin 主题、四窗+auto；未做 125%/150% compact 长稳、未做主题轮换/大量开合面板/多实例、未做内存压力/7×24；300s 结果不外推小时级无泄漏，只报告实测趋势。

## 5. 问题与处理

- 便携 `.zip` 被 `.gitignore` 忽略且 `_analysis/refs` ignored：zip/目录不提交（体积/许可是发布物）；脚本/报告/测试/截图入库。
- 构建 verify 初版误把输出里版本字符串 `2.1.4 12.1.1` 当须包含 `'unicorn'` 而误判失败；修正校验（rc0+版本+ui-info schema），重建通过；非运行时故障。
- manifest 初版未拷 `tools/` 导致 plan/actual 差 28KB；修 copy_tree 后两者一致（manifest 自身/README/bat 为新增文件）。
- 首轮 30s soak 的 auto 误报（见 §3.1）已修并保留原记录；另一条 30s 通过样本 `auto_update_samples=6/6`。
- 控制台显示日文/中文标题乱码是 PowerShell 代码页，JSON/CSV 文件为 UTF-8；报告按 JSON 键值。

## 6. 收据

- 初轮提交：`266df44`（gate 677 passed/364.82s/四项396.3s/AV149/exit0；clean-clone 首轮因主代理错写测试文件名 focused/no-font 未跑，后修正；历史）。
- **reviewer-v35-c4 初轮**（`_analysis/m113_review_v35_c4.md`）：**0 Blocker / 3 Major / 9 Minor / 8 Nit**；修复 M1（detached pythonw 真实 None + sentinel rc0/rc2）、M2（空窗/中途死亡/metrics 缺失/auto 阈值）、M3（--replace/--zip 安全、先校验后覆盖、拒绝危险路径）；Minor：-sE 隔离/clean notices/自检产物清理/检查清单/`--check-only` 缺资产/soak 产物入库口径/初始 metric 说明；unicorn 无 license 文本已记录缺口。
- **修订后提交**：**`70db64a`**（v35.0 Phase C4 复核修复；10 files changed +294/−71）。
- 测试：collect **678**（673+5）；源 def **664**；22 UI focused **181**；+session 198；新增 `tests/test_c4_tooling.py` 5。
- **修订后全量 gate**（HEAD `70db64a`，2026-12-20 03:29:55 本机）：`_analysis/m113_gate_v35_c4_final.txt`：**678 passed, 0 skipped, 1 warning in 361.92s**（pytest 362.6s；verify_all 19.7s；verify_lv 10.4s；consistency 0.8s；四项 **393.5s**；AV149；exit0）。
- **修订后辅助/无字体**（HEAD `70db64a`）：verify_evening / selfcheck / demo --fast 全 exit0（结论全部通过；`m113_verify_c4_final.txt` / `m113_selfcheck_c4_final.txt` / `m113_demo_c4_final.txt`）；无字体 **198 passed, 5 skipped in 17.24s** exit0（`m113_nofont_c4_final.txt`；22 UI focused + C4 5 + session = 24 文件）。
- **修订后 clean-clone**（HEAD `70db64a`，03:30:40–03:31:45）：`_analysis/refs/clean_clone_c4_final.zip` **10,640,722 B**；`_audit_cleanclone_c4_final` +2 资产；**tracked 4077 / initial 4079**；collect **678（2.17s；exit0 2.6s）**；selfcheck 3.0s；focused（22 UI + C4）**186 passed（18.2s）**；fast gate **30.8s**（verify_all 19.5 / verify_lv 10.5 / consistency 0.8；四项 30.7s；exit0）；demo 10.8s；全 exit0（`m113_clean_clone_v35_c4_final.txt`）。
- **reviewer-v35-c4 addendum**（`m113_review_v35_c4.md` §addendum）：**M1–M3 均闭环；0 Blocker / 0 剩余 Major**；独立确认 zip 43,038,909B/SHA e4f99069…f2885765/1,882 entries、`_analysis` 仅 p0_image、-sE 隔离 ENABLE_USER_SITE=False、detached pythonw None sentinel、加固 summarize 原样本全 PASS。余非阻断 Minor/Nit：`proc_metrics` Win32 返回值未检查；`PORTABLE_README` 许可句与 NOTICES 有措辞矛盾（NOTICES 已说明 unicorn 缺口）；`--replace` 先删旧 out 再校验 zip（无效 zip 可能先毁旧构建目录，但不会删非本工具目录）；`.tmp` 可预测名；`csv_contract` 测试名/CSV 未直接断言、pyinstaller 环境断言；验收表 C2 行旧“未做 C3/C4”措辞已注明时点；zip 非字节可复现（SHA 仅本次构建；未声称可复现）。

## 7. 复核后残余与口径

- 本轮结束可接受残余（不阻断）：上列 6 Minor+2 Nit 均为证据/健壮性增强项，不影响 M1–M3 闭环/门禁/产品路径；后续若继续改 tools，可先补 Win32 API 返回值检查、把 `--replace` 的 zip 目标校验提前到删旧目录前、用 ASCII/UTF-8 BOM 的 bat、固定 zip mtime 做可复现构建；当前 zip SHA 只对应该次本地产物。
- 便携目录在 C4 最终构建后未再运行（验证在 zip 解包临时目录执行后删除）；**C4 时**目录快照 1,882 文件/130,605,051B（post-D 加固重建后当前为 1,887 文件/130,636,958B，见 m117）；若用户运行会在 `_analysis/` 与根产生 frame/debug.log，属预期运行产物，不在 zip/manifest 计数内。
- C3 真实输入仍未验（m112 负结果，前台拒绝未绕过）；soak 30/90/300s 不证明菜单真实点击；不外推小时级无泄漏。
