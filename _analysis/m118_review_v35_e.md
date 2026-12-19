# m118 · reviewer-v35-e 独立复核报告（v35.0 Post-D 加固与长稳复验）

- **复核者**：reviewer-v35-e（独立只读子代理）
- **复核对象**：`HEAD 2a3759b` 相对父提交 `a93cd68`（23 files，+20635/−37；大块为 900s/compact125 soak 新增数据）。
- **工作目录**：`F:\gfx100s-emulator\pentax`；复核开始时 `git status --porcelain` 为空、`HEAD=2a3759be5bbb235d0afb59e50b118f9e1fae1973`。
- **边界/方法**：未运行 pytest、全量 gate、CI、长 UI 或重任务（主代理正在跑）。未改代码、测试、既有文档或产物；**唯一写入本文件**。做了短命只读检查：`git diff`、JSON/CSV 解析、用当前 `summarize` 对原样本内存复算、zip/manifest/SHA/目录核对、`doc_guard.py` 实跑、临时目录解包 zip + 投毒 `PYTHONPATH` 的便携 `-sE -B --ui-info`/`--selfcheck` 复跑（临时目录已删）。

## 0. 结论摘要

**0 Blocker / 2 Major / 4 Minor / 3 Nit。**

工具加固与两份真跑产物的硬数字**基本自洽**：900s 与 compact125 的采样/auto/内存/CPU/句柄/GDI 与 m117、入口 §10 表逐项一致；DWM 可见 bounds 与 lead 的 CUA 数值完全一致，`raw=false` 有据且应保留；便携 zip/SHA/manifest/目录大小/许可句/隔离解包均可复现。**没有发现新的产品/工具回归**。

但有两项收尾前应处理：**(M1)** README/CHANGELOG/验收/收口/入口 的当前 artifact 数字未改全：3 处仍写 `1,882/130,636,958B`（应为 1,887），4 处仍写 `≈124.55MiB`/`≈41.05MiB`（应为 124.58/41.06），且 C4 历史段被混入 post-D 新 hash；**(M2)** `doc_guard` 默认 11 文件仍不含本轮主报告 m117，m117:51/55/56 仍是待填收据，且新正则不匹配“待本轮提交后填”，所以“11 文件 0 命中”不能当作当前活跃文档无未完成收据的证据。

## 1. 独立复算通过的关键事实

### 1.1 `ui_soak` 产物（读 JSON/CSV + 当前 summarize 内存复算）

- **900s** `_analysis/soak_v35/ui_soak_900.json`：180 采样、`window_counts` 全 4（每 5s，t=0→895.18）、`auto_updates=auto_update_samples=180`、`exit_code=0`、`fail_reasons=[]`、`bounds_stable_after_settle=true`、`all_bounds_in_workarea=true`；WS 首/末/最高 193.08/195.14/195.26MiB；Private 166.16/167.19/167.43；CPUΔ 60.61s；句柄 488–494；GDI 204–210。**与 m117 §3.1、入口 §10、验收表逐项一致**。4 窗 raw bounds 全在 2560×1392（main [8,8,1050,1332]/float [1061,7,529,447]/body [1061,668,804,319]/controls [1579,7,601,665]）。
  - **旧 schema 事实**：该 JSON 的 summary 没有 `all_getwindowrect_in_workarea`/`bounds_basis`，720 个窗口样本 0 个含 `visible_bounds`（900 起跑于 04:15:52，加固前加载的旧进程）。我用**当前** `summarize` 对原样本内存复算：`pass=true, fail_reasons=[], visible_in_work=true, raw_in_work=true`（回退 raw），故“复算仍 PASS”为真，但复算结果**未落盘**。
- **compact125** `ui_soak_compact125_120.json`：24 采样、4 窗×24、auto 24/24、pass、exit0；`work_area=[0,0,1366,728]`、`real_work_area=[0,0,2560,1392]`、`simulated_workarea=true`；WS 193.16/194.66/194.67；Private 165.93/167.08/167.17；CPUΔ 7.13s；句柄 491–494；GDI 206–208（与 m117 §3.2 一致）。
  - 96/96 个窗口样本有 `visible_bounds`，24 采样稳定：main `[165,8,1036,704]`（右1201/底712）、float `[9,2,623,470]`（632/472）、body `[33,26,948,320]`（981/346）、controls `[57,25,718,701]`（775/726）——**与 m117:44 所列 CUA 值逐项完全一致，且我独立验算各右/底边都 ≤1366×728**。
  - raw：main `[158,8,1050,711]`、float `[2,2,637,477]`、body `[26,26,962,327]`、controls `[50,25,732,708]`；唯一越界是 controls 底 25+708=733>728（5px）。`all_bounds_in_workarea=true`、`all_getwindowrect_in_workarea=false`、`bounds_basis` 正确；**raw=false 是 GetWindowRect 的真实事实，必须保留**。
  - 用当前 `summarize` 内存复算：`pass=true, visible_in_work=true, raw_in_work=false`，与文件 summary 一致。
  - **CUA 边界**：CUA `getWindows` 是 lead 的观察，不是本复核的独立观察（仓库无 CUA 原始输出/截图）。但 DWM 数值与 lead 报告值完全吻合、算术一致，raw/visible 之差（732×708 vs 718×701）与不可见 resize border 的解释相容；足以把首轮 raw-only fail 归为口径问题，**不足以**把第一轮失败产物当已保留证据（见 m3）。

### 1.2 便携 artifact（`_analysis/refs/portable_v35/`，本地 ignored）

- `PENTAX-K3II-v35.0-portable.zip`：**43,053,315B**，SHA-256 **491efc7273c3e2d8141bedf4c5f9b922b2e7fc7f9c4e9bd8c36d0c1dc382ac1b**，**1,887 entries**，testzip=None，解压总字节 130,636,958；目录 1,887 文件/130,636,958B（与 zip 解压一致）。
- manifest：`verify_ok=true`，`verified_commands` 3 条全 rc0；`plan_total_files=1883`、`plan_total_bytes=130,609,951`、`actual_files_before_manifest=1886`、`actual_bytes_before_manifest=130,612,174`、`actual_files=1887`；`fonts_included=false`、`pyinstaller_available=false`（本机 `find_spec('PyInstaller')`=None 复核）；`licenses_metadata` 含 unicorn `License: BSD License`/Requires-Python 与 Pillow `License-Expression: MIT-CMU`/Requires-Python（说明 `--python-prefix` 生效）。
- 目录 `tools/` 7 个（build_portable、ci_local、collect_receipts、doc_guard、real_input_probe、release_check、ui_soak）；`_analysis` 仅 `p0_image.bin`（zip 内同）；无 verify 产物。
- **README 许可句 vs NOTICES vs 实际文件**：三者一致。README 的“CPython PSF（LICENSE.txt）、Pillow MIT-CMU（dist-info/licenses/LICENSE）、Tcl/Tk 目录许可文件随包；unicorn 仅 METADATA BSD 声明、已安装 wheel 未附全文，详见 NOTICES”与 NOTICES 文本一致；实际存在 `LICENSE.txt`、`Lib/site-packages/pillow-12.1.1.dist-info/licenses/LICENSE`、`tcl/tk8.6/license.terms`（及 demos），确无 unicorn 独立 license 文件。
- **解包+投毒 PYTHONPATH 可重复**：我在 `%TEMP%` 解包 zip 新目录、设 `PYTHONPATH=C:\nonexistent_poison_path`、cwd=包目录，便携 `python.exe -sE -B run_ui.py --ui-info --sim-workarea 1366x728 --ui-scale 1.25` → rc0（`simulated:true`、`viewport_class:compact`、`fit_main:[1034,672]`、`ui_scale_effective:1.25`）；`--selfcheck` → rc0、“自检结果：全部通过”；随后临时目录已删。表述准确、可重复。

### 1.3 `doc_guard` 与测试（只读实跑/静态）

- 默认 `tools/doc_guard.py --json`：`ok=true, hits=0`；scanned 11 = README、CHANGELOG、VERSION、6 个 v35 文档、m114、m115。与 m117:29 描述一致。
- 静态测试函数：全仓 78 个 `test_*.py`、`def test_` **670** 个（AST 同值）；C4 文件 5 个测试、D 文件 6 个测试，diff 仅改名/扩展既有函数，无增删 → 与“源 def 670 / 684（未实跑）/C4 5+D 6”一致。未运行 pytest，collect 684 未独立实跑。

## 2. Blocker

**无。**

## 3. Major

### M1. 当前 artifact 的硬数字在 5 处活跃文档写错/混入历史，C4 历史与新 artifact 边界被部分抹掉

**实测真值**：含 manifest **1,887** 文件 / 130,636,958B = **≈124.58MiB**；zip 43,053,315B = **≈41.06MiB**；1,887 entries；SHA 491efc72…382ac1b。

- `README.md:369`（C4 历史条目）：`含 manifest 1,882/130,636,958B（≈124.55MiB）；zip 43,053,315B（≈41.05MiB）SHA-256 491efc72…`。文件数应为 1,887、MiB 应为 124.58/41.06；且该行是 “Phase C4” 历史条目却写 post-D 新 hash/新字节（m113:27-28 的 C4 最终是 1,882/130,605,051B、43,038,909B、e4f99069…），与 README:365 “C4 时 e4f99069… 为历史”自相矛盾。
- `CHANGELOG.md:26`（C4 条目）：`含 manifest 1,882/130,636,958B；zip 43,053,315B（1,887 entries…`。1,882 与 1,887 冲突（应 1,887）；C4 历史同上被改写。
- `docs/PENTAX-K3II-最终验收-v35.0-2026-12-20.md:58`（C4 行）：`含 manifest 1,882/130,636,958B；zip 43,053,315B（≈41.05MiB）SHA-256 491efc72…`。应为 1,887、41.06MiB。
- `docs/PENTAX-K3II-收口-v35.0-2026-12-20.md:120`（§9.2 “C4 交付与实测”）：`1,887 文件/130,636,958B（≈124.55MiB）；zip 43,053,315B（≈41.05MiB）`。MiB 两处应为 124.58/41.06；并把 post-D hash 写进了标题为 C4 的历史小节（无 C4/post-D 说明）。
- `docs/PENTAX-K3II-当前入口-v35.0-2026-12-20.md:90`（§7.2 C4 段）：`1,887 文件 / 130,636,958 B（≈124.55 MiB）`、`43,053,315 B（≈41.05 MiB）`。MiB 应为 124.58/41.06；同为 C4 小节写新 hash。

**对照正确处**：`发布前清单:46`（41.06MiB）、`入口:141`（124.58/41.06）、`验收:94`、`收口:160`、`README:365`、`CHANGELOG:45` 均正确。可见是漏改而非口径选择。

**为何 Major**：这些是当前生效的交付/验收文档（不是历史报告），同一 artifact 在同一批文档中有 1,882 vs 1,887 两个文件数、124.55 vs 124.58、41.05 vs 41.06 两组大小，且 C4 历史段被改写成 post-D 值——读者无法据文档判断 C4 最终产物到底是什么。发布前清单第 44 行还写“当前 artifact（post-D 加固重建）”，数据不一致会直接打脸“数字以报告为准”。

**建议**：以 manifest/实测重算为准统一：所有 post-D 描述用 **1,887 / 130,636,958B（124.58MiB）/ 43,053,315B（41.06MiB）**；C4 历史段恢复原值（1,882 / 130,605,051B / 43,038,909B / e4f99069…）并加一句“post-D 现为 m117 的 1,887/491efc72…”；或把这些段整体改标为 “当前 post-D artifact”。改后对 5 个文件做一次全文搜 `1,882|124.55|41.05|491efc72|e4f99069` 复核。

### M2. `doc_guard` 仍漏掉本轮主报告 m117 的待填收据；新“未来时”模式又漏掉 m117:51 的措辞（11 文件 0 命中不覆盖 m117）

**证据**：
- `tools/doc_guard.py:16` 的 `REPORT_FILES` 仍只有 m114/m115；`active_files` 不含 `_analysis/m117_post_d_hardening_soak.md`。默认实跑 `ok=true, hits=0`（11 文件）。
- m117 实际仍是未完成收据：`m117:51` “收据：待本轮提交后填（见 §5 更新）”；`m117:55` “提交：待填（见收尾提交/入口 §10）”；`m117:56` “全量 gate/辅助/无字体/clean-clone/reviewer：待填。”；`m117:57` “最终 release_check strict 以新 hash 校验通过”仍是未来时。
- 我把 m117 显式传给 doc_guard：`ok=false`，命中 3 行——`:29` 与 `:50` 命中“最终门禁后填入”（是报告**描述模式本身**的句子，属自命中误报）、`:55` 命中“待填（”。而 `:51` 的“待本轮提交后填”**任何现有模式都不匹配**（`待填（` 要求紧邻的“填（”）。
- `tests/test_d_engineering.py:32-38` 只证明“收尾时补录”会命中，未证明“已补录”不误伤，也未正向测试“最终门禁后填入”；测试里的“门禁后填入本节”其实由旧模式“填入本节”命中。

**为何 Major**：这正是 reviewer-v35-d 的 M1 同类问题（“守卫 PASS 不覆盖当前主报告待填”）。在 2a3759b 上“活跃文档无待回填”的结论只在排除 m117 后成立；若直接以本提交收尾，m117 §4/§5 仍是待填。另，新加的两个模式之一在新增报告里立刻出现自命中（29/50）与漏检（51），说明模式/范围都未收口。

**建议**：①把 m117 加入 `REPORT_FILES`（则扫描数为 12，相关文档的数字同步改），待最终 gate/clean-clone/review 后填实 §5 与 :51；②把 m117:29/50 改写为不复述字面触发词（如“未来时收据措辞模式”）以免自命中；③模式补“待…后填”“待填。”一类（如 `待[^。\n]{0,8}填[（。\n]`），同时保留 `(?<!已)`；④测试补：`最终门禁后填入` 正命中、“已补录”不命中、m117 加入扫描后默认 PASS。

## 4. Minor

### m1. 新核心逻辑几乎没有单测；`test_c4_tooling.py:103` 还把 PyInstaller 断言放宽了

- `tests/test_c4_tooling.py:54-89` 的 `summarize` 用例全用旧式 `bounds`（无 `visible_bounds`），**未覆盖**：visible 界内但 raw 越界仍 pass（正是 compact 场景）、`all_getwindowrect_in_workarea`/`bounds_basis` 的值、visible 越界而 raw 在界须 fail、`visible_bounds` 缺省回退 raw。也就是说新增 DWM 判定只有真跑产物间接证明，测试无回归护栏。
- 未覆盖：`exit_code` 非 0/None 必 fail（需走 main 或抽函数）、`--replace` 允许覆盖的正向路径、PID 临时名、`_license_for(..., python_prefix)` 用自定义 prefix、README 许可句与 NOTICES 一致性。
- `tests/test_c4_tooling.py:103` 把 `plan['pyinstaller_available'] is False` 改成 `isinstance(..., bool)`，本机 `find_spec` 仍为 None、manifest 也是 false；在未装 PyInstaller 的环境里这步放宽没有理由，反而让“未用 PyInstaller”失去回归断言。建议改回 `is False`（若担心别的环境装了，应明说）。
- 建议：在既有函数内补断言（保持 684 计数）或新增测试（同步改 684/670 与文档计数）。

### m2. 900s 产物是旧 schema（无 visible_bounds / raw 诊断 / bounds_basis），复算只做了内存、未留产物；入口 §10/验收未注明

- 证据：900 JSON summary 无 `all_getwindowrect_in_workarea`/`bounds_basis`，720 窗口样本 0 个有 `visible_bounds`；CSV 的 bounds 列仅 raw。只有 m117:36 括号里写了“运行于加固前加载的旧进程；数据由加固后 summarize 复算仍 PASS”。入口 §10、验收:91 把它直接放在“加固”之后，未说是旧 schema 的 run；也没有任何文件保存那次复算的输出（我复算得出 pass=true/raw_in_work=true，但无法据此成为“产物”）。
- 影响：读者若打开 `ui_soak_900.json` 找不到新字段，会怀疑“DWM 并记/raw 诊断”没生效；且复算声明不可审计。建议把复算结果落盘（如 `_analysis/soak_v35/ui_soak_900.resummarize.json`，注明旧样本回退 raw）或至少在入口 §10/验收:91/README 对应句加“旧 schema、无 visible_bounds，raw 全在界”。

### m3. compact125 首轮 raw-only 失败产物被 `--replace` 重跑覆盖，未保留；m117 未说明此点

- `_analysis/soak_v35/` 只有 `ui_soak_compact125_120.{json,csv,log}`（mtime 04:35–04:37，是 PASS 重跑），没有首轮 raw fail 的 json/csv/log 或备份。m117:43 只叙述了首轮 fail 的数字，**没写“原输出被覆盖、未保留”**。
- 可替代证据仍在：现 PASS JSON 的 raw 字段显示 `controls [50,25,732,708]` 底 733>728 且 `all_getwindowrect_in_workarea=false`，其余 3 窗 raw 在界；`all_bounds_in_workarea=true`（visible）。故 raw fail 可由保留产物复核，DWM+CUA 的归因也站得住。
- 建议：m117 §3.2 明写“首轮 raw-only 产物已被 `--replace` 覆盖，未保留；其 raw 失败可由现产物的 raw 字段与 `all_getwindowrect_in_workarea=false` 复核”，并把 “可见界 PASS” 的限定词保留在入口 §10（该处只写 PASS，虽随后有 raw=false 说明）。**raw=false 必须继续保留**，不要改成 visible 口径后删 raw。

### m4. m113 历史报告的“当前目录=…1,882/130,605,051B”已不是当前；m115 注记的 e4f99069 引述不实

- `_analysis/m113_v35_c4_package_soak.md:97`：“当前目录=manifest 快照 1,882 文件/130,605,051B”。实际当前目录是 1,887/130,636,958B。虽然文件头 post-D 说明已标注历史，句中的“当前”仍会误导；建议改为“C4 最终构建时”。
- `_analysis/m115_phase_d_engineering.md:1` 写“C4/D 历史 hash e4f99069… 保留于 m113/m115 历史收据”，`当前入口:143` 写“m113/m115 的 e4f99069/43,038,909 为 C4/Phase D 历史状态”——实测 m115 全文没有 `e4f99069` 或 `43,038,909`（只有 m113 有）。建议把 m115 的注记改为“见 m113 历史收据”。

## 5. Nit

- **n1** `CHANGELOG.md:47` 末尾“**1000+ 行测试自动/手动准备。**”是莫名其妙的残留短语（与 soak 结果无逻辑关系，也无对应证据），建议删掉。
- **n2** `docs/PENTAX-K3II-文档索引-v35.0-2026-12-20.md:20` 的 C4 行现在放 post-D 新 hash（虽括注“post-D 加固重建，m117”）；C4 历史行宜保留 e4f99069 旧值、另加 post-D 行，或明确写“C4（历史）…→ post-D 现为 …”。
- **n3** 验收/CHANGELOG 的 Post-D 段没有复述 m117:39 的“**不外推小时级无泄漏**”边界（只有 C4 旧行/ m117 本身有）；“PASS”二字单独看易被外推，建议 Post-D 段也带一句。

## 6. 本复核未独立验证/限制

- 未运行 pytest/全量 gate/clean-clone/release_check strict；`collect 684`、`684 passed`、`22 focused 181` 均为文档/提交说明口径，未实跑（静态 `def test_` 670 与 C4 5/D 6 已核）。m117 §5 的最终收据尚未填（见 M2）。
- CUA `getWindows` 读到的可见 bounds 是 lead 的观察，不是本复核的独立观察；本复核只核对了 DWM 产物值与 CUA 报告值逐项一致、边界算术成立。
- 未运行 `tools/real_input_probe.py`（按要求不执行/不重试 C3 前台）；只静态读了源码（新文件 62 行，不自动点击、默认 90s watchdog，`handle_key` 包装仅日志）。
- 首轮 raw-only 产物不在仓库（见 m3），未保留历史 hash e4f99069 的旧 zip（重建覆盖，m113 标历史）。

## 7. 收尾意见

**无 Blocker；M1、M2 修完即可收尾（M1 是纯文档数字/历史纠正，M2 是 doc_guard 范围 + m117 收据）。** 其余 Minor/Nit 不阻断，建议顺手处理 m1、m2、m3 的说明性补丁；最终 gate/clean-clone 结果仍以主代理实跑为准。

---

## §addendum · 复查 `7f5f9a2`（相对 `2a3759b`；13 files，+155/−26）

- 复核时点：2026-12-20 04:50 左右；`HEAD=7f5f9a2085b732ff2a0a5199208324537b46fa83`，`git status --porcelain` 为空（m118 已入库）。只读复查；未跑 pytest/gate/clone/release_check。做了：diff 全读、`doc_guard` 默认实跑（12 文件）、既有/新增正则逐行内存测试、静态测试函数计数、gate 日志与全文数字 grep。**只追加本 addendum，不改前文。**
- **结论：M2 已闭环；M1 仅部分闭环 → 仍有 1 个剩余 Major（M1 残留，3 个活跃文档）。尚不能对 7f5f9a2 说“0 剩余 Major”。** 其余条目状态见下表。

### 复查状态表

| 项 | 状态 | 依据 |
|---|---|---|
| M1 数字混写 | **未闭环（Major 残留）** | 入口:90、收口:120 已正确恢复 C4；但 README:369、CHANGELOG:26、验收:58 仍错，见 A1 |
| M2 doc_guard 漏扫 m117 | **闭环** | 默认扫描 12 文件含 m117，ok=true/hits=0；m117 已无 pending 词；新正则逐行验证；见 A2 |
| m1 测试覆盖 | 部分闭环 | visible_bounds/raw 合成用例已加入且断言正确；exit_code 主流程/--replace 正向/PID tmp/prefix license/README 许可句仍无测试（Minor 保留） |
| m2 900 旧 schema | 未处理（Minor 保留） | 入口§10:139、验收:91 仍未注明 900 产物无 visible_bounds/raw 诊断；只有 m117:36 写了旧进程 |
| m3 首轮 raw-only 未保留 | **闭环** | m117:43 已明写“被 --replace 重跑覆盖、未入库保留”，并说明当前 raw 字段可复核 |
| m4 m113:97 / m115 注记 | 基本闭环 | m113:97、m115:1 已改；`入口:143` 仍写“m113/m115 的 e4f99069/43,038,909 为历史”而 m115 无此串（降为 Nit） |
| n1 CHANGELOG 残留 | 闭环 | CHANGELOG:47“1000+ 行…”已删 |
| n2 索引 C4 行 | 闭环 | 索引:20 恢复 e4f99069…（C4 历史） |
| n3 不外推小时级 | 基本闭环 | README:365 已补“不外推小时级/多主题/真实菜单交互无泄漏”；验收 Post-D 行仍无（非阻断） |

### A1. M1 残留（Major，仍必须修）——3 个文件各 2 个错值

当前 `README.md:369`、`CHANGELOG.md:26`、`docs/PENTAX-K3II-最终验收-v35.0-2026-12-20.md:58` 仍写：

- `含 manifest 1,882/130,636,958B`（或 `1,882 文件/130,636,958B`）——**字节数错**：C4 历史 post-manifest 是 **130,605,051B**（130,636,958 是 post-D 新 artifact 的字节数）；`≈124.55MiB` 恰好对应 130,605,051B。
- `SHA-256 e4f99069…8543b`——**短 suffix 错**：C4 最终 `e4f99069f672501b09c4a3873cef3094d1a4a396520fea067e964276f2885765` 的 suffix 是 **f2885765**；`8543b` 来自更早一轮 `4c0b417c…8543b`（43,035,454B，见 m113_review_v35_c4.md:15），不是 C4 最终。
- 对照正确处：`入口:90`、`收口:120` 现在的 C4 行已写全 `1,882 / 130,605,051B / 43,038,909B / e4f99069…f2885765`；`m113:27-28` 亦是此值。故 3 个文件是漏改，m117:56“已恢复 C4 历史 e4f99069/43,038,909/plan1878 等”的表述在 3 个文件上还没兑现。
- **修法**：3 个文件把 `1,882/130,636,958`→`1,882/130,605,051`（验收与 README 的“文件”写法相应），`e4f99069…8543b`→`e4f99069…f2885765`；随后 `git grep -n -E '1,882[^\n]{0,20}130,636,958|e4f99069…8543b'` 应为 0（m118 旧文除外）。

### A2. M2 已闭环（实测）

- `tools/doc_guard.py:16` `REPORT_FILES` 已加 m117；默认 `--json`：`ok=true, hits=0, scanned=12`（含 m117_post_d_hardening_soak.md）。
- `tools/doc_guard.py:14` 新增 `待本轮[^\n]{0,20}(?:填|补)`。内存逐行验证：`__PLACEHOLDER__`、`待回填`、`FINAL_HEAD`、`最终门禁后填入`、`收尾时补录`、`待本轮提交后填` 全部命中；好文件含 `已补录；已回填并复核。` 0 命中（无 `(?<!已)` 反转误报）。
- `_analysis/m117_post_d_hardening_soak.md` 已无 `待填|待本轮|待回填|待补|待最终|评审中|待复核` 命中；§4 实填 `2a3759b` gate；§5 实填 reviewer-e 初轮与修复；§3.2 披露首轮 raw-only 输出被覆盖。
- `_analysis/m118_gate_v35_e_2a3759b.txt` 与 m117:51 一致：`684 passed, 1 warning in 359.19s`；四项 389.4s；wrapper exit=0 @04:47:13；AV149。
- 测试改动未新增测试函数：静态 `def test_` 仍 **670**（78 个 `test_*.py`），C4 5 / D 6 不变；`tests/test_d_engineering.py:33-41` 的坏/好样例覆盖了新措辞与“已补录/已回填”。
- `tests/test_c4_tooling.py:72-83` 新增的 visible vs raw 合成用例断言正确（可见界在 work + raw 越界 → pass 且 raw=false 且 bounds_basis 含 visible_bounds；反向 → fail left work area）；未新增函数，684 计数不变。

### A3. 仍余的非阻断项（原 Minor/Nit 保留/降级）

- **m2（Minor）**：900 产物仍为旧 schema（无 visible_bounds/raw 诊断/bounds_basis，复算仅内存）；`入口§10:139`、`验收:91` 仍未注明，只有 m117:36 写了“加固前旧进程”。建议各加半句“旧 schema / raw 全在界”。
- **m1（Minor）**：`exit_code` 非 0/None 主流程、`--replace` 正向、PID 临时名、`--prefix` license、README 许可句仍无单测；我未在 m117/文档找到这些残项的明确“未加单测”语句（grep 无），若已承诺“文档列残”请补一行，否则保持 Minor。
- **m4 Nit 余项**：`当前入口:143` 仍写“m113/m115 的 e4f99069/43,038,909 为 C4/Phase D 历史状态”，但 m115 无此串（只有 m113）；建议改“m113 的…”。
- **n3 余项**：README 已补“不外推小时级”，验收 Post-D 两行仍无该限定（C4 旧行/README 有）；非阻断。
- **新增观察（Nit，交付前注意）**：`_analysis/m118_gate_v35_e_final.txt` 与 `_analysis/m118_gate_v35_e_2a3759b.txt` **字节完全相同**（SHA-256 均 `75A96D2C…4F531`，mtime 均 04:47:13），当前无文档引用 `_final` 文件。它不是 7f5f9a2 的 gate，请勿在收尾收据引用；7f5f9a2 gate 跑完后应覆盖或删除。
- **历史措辞 Nit**：`README.md:366` 的 Phase D 段把“收尾 doc_guard 11 文件 0 命中”改成了“12 文件 0 命中”（当时是 11，现默认 12）；如为“当前状态”措辞可接受，否则建议保留历史 11 并另注现 12。

### A4. 边界

未运行 pytest/全量 gate/clean-clone/release_check；684/359.19 等取自 `m118_gate_v35_e_2a3759b.txt` 与 m117；7f5f9a2 的 gate 尚未出。CUA 观察边界同前文 §6（未重复观察）。除本 addendum 外未改任何文件。

---

## §addendum-2 · 复查 `9f40621`（父 `7f5f9a2`；6 files，+62/−8）

- 复核时点：2026-12-20 04:58 左右；`HEAD=9f4062190f07a3c0b7b621371b7306ba81a855b2`，`git status --porcelain` 为空、tracked **4104**。只读复查：diff 全读、全文 grep、`doc_guard.py` 实跑、gate 日志内容/哈希核对；未跑 pytest/gate/clone/release_check。只追加本 addendum。
- **结论：0 Blocker / 0 剩余 Major；M1 闭环（M2 在 7f5f9a2 已闭环）。** 原 2 Major 均闭环；原 Minor 已修或如实列残；仅余非阻断 Nit。

### 已核实（M1 闭环）

- **3 处残留全部改正**：`README.md:369`、`CHANGELOG.md:26`、`最终验收:58` 现为 `1,882/130,605,051B` 与 `e4f99069…f2885765`；全文 grep 在活跃文档中已无 `1,882/130,636,958`、无 `e4f99069…8543b`（`8543b` 仅存于历史 m113_review 的早轮 `4c0b417c…` 记录及 m118 旧文）。`入口:90`、`收口:120` 仍正确；C4 五处口径一致（plan 1,878/130,578,184B、pre 1,881/130,580,267B、post 1,882/130,605,051B、zip 43,038,909B、1,882 entries、e4f99069…f2885765）。
- **历史/当前分离**：README Phase D 恢复“11 文件 0 命中”，Post-D 行保留“12 文件 0 命中”（已核）；`入口:143` 已改为仅 m113 持有 e4f99069/43,038,909 历史，m115 另句。
- **900 旧 schema 注明**：`入口§10:139`、`验收:91` 已加“加固前旧 schema、无 visible_bounds/raw 诊断字段、summarize 内存复算 PASS、未改写 JSON”；`m117:36` 同。m2 闭环。
- **残项列明**：`m117:30` 明列 exit_code 主流程 / --replace 正向 / PID tmp / prefix license / README 许可句未单独单测、PyInstaller bool、preflight 负例与重建/解包覆盖；不再以“全自动覆盖”表述。原 m1 作为已披露残项接受，不阻断。
- **gate**：`_analysis/m118_gate_v35_e_7f5f9a2.txt` 实读：`684 passed, 1 warning in 358.26s`；四项 388.5s；AV149；wrapper exit=0 @04:56:35。其 SHA-256 `C8F343F6…34AEB` 与 `m118_gate_v35_e_final.txt` 相同，旧 `2a3759b` 日志为 `75A96D2C…4F531`，二者已区分（前轮重复问题消除）。
- `doc_guard.py` 实跑：`PASS；扫描 12 文件，命中 0`；测试函数仍 670 / 684 未变；`m118_review_v35_e.md` addendum 已随 9f40621 入库。

### 剩余 Nit（均不阻断）

- m117 §5 / 入口 §10 / 验收表尚未写入 7f5f9a2 的 gate 358.26s 与 reviewer-e addendum-2 收据（预计由收尾文档提交补；现 doc_guard 0 命中不代其已写）。
- 验收 Post-D 表仍未复述“不外推小时级”（README:365 已有）；不影响诚实边界。
- gate 日志位于 `.gitignore:13 _analysis/*.txt`（未入库，与 m116 先例一致）；若收尾称“日志另存”，读者应以本地产物为准，必要可在收尾说明。

### 边界

未运行 pytest/全量 gate/clean-clone/release_check；358.26/684/388.5/04:56:35 取自 lead 的 gate 日志实读。未重复 CUA。除本 addendum-2 外未改任何文件。


