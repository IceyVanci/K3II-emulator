# reviewer-v35-c4 独立复核：v35.0 Phase C4（266df44 vs a36dc45）

> 只读复核；未改代码/测试/文档/产物（仅新增本报告）；未启动 pytest / 全量 gate / 长 UI / soak；使用短命只读 Python 与文件计算。未采信 lead 正在跑的全量 gate 作结论。
> 方法：`git diff a36dc45 266df44` 全量阅读（24 files，含 run_ui.py、tools/build_portable.py、tools/ui_soak.py、tests/test_c4_tooling.py、m112/m113、四份文档与 soak 产物）；zip/manifest/CSV/JSON 独立复算；pythonw 无标准流对照探针；便携解释器 sys.path 探针。

## 0. 总评

- **0 Blocker；3 Major；9 Minor；若干 Nit**（详见下）。
- 数值与产物总体**对得上**：zip 43,035,454B / SHA-256 `4c0b417c…8543b` 复算一致；soak 30/90/300 的 JSON/CSV 采样、auto、bounds、内存/CPU/句柄/GDI 与 m113 表、入口数字逐项一致；C3 负结果保留、未绕过；未发布/未上传/未签名/未干净机/未双击 bat/未真实点击/不外推小时级无泄漏等标注充分。
- 3 个 Major 都是**证据/安全**，不是产品功能回归：(M1) pythonw 的“None guard”测试用 `capture_output=True`，实际 `sys.stdout` 不是 None，旧代码也能过；(M2) `summarize` 的“窗口数”失败条件对非首采样不生效，空窗样本被静默剔除；(M3) `--replace` 仅拒 repo 根/盘符根，父目录等仍会被 `rmtree`，`--zip` 对已存在任意路径无条件 `unlink`。
- 产品级 pythonw None guard **修复本身有效**：我用 `DETACHED_PROCESS|CREATE_NO_WINDOW` 且不重定向 stdio 的 pythonw 复测，`run_ui.py --ui-info` rc0、`--ui-info --ui-scale 9` rc2。

## 1. 独立复算/核对通过的硬数字

- zip：43,035,454 B；SHA-256 `4c0b417cb319260c7b7dc2a5fa1f755a5a834e4f88756e25d3874b8c2ab8543b`；`zipfile.testzip()` None；1,881 个文件条目、0 目录条目；解压总字节 130,596,662。
- manifest：`plan_total_files=1878 / 130,572,820B`；`actual_files_before_manifest=1880 / 130,574,074B`；（写 manifest 后）`actual_files=1881`；`verify_ok=true`；`verified_commands` 两条 rc0（2.1.4 12.1.1；ui-viewport-v1）；`fonts_included=false`；`pyinstaller_available=false`；assets `p0_image_bin=16838656`、`boot_k3s_included=true`（859,973B）。
- 目录现状：1883 文件 / 130,616,247B = zip 快照 1881/130,596,662 + 运行后新增 `_analysis/frame_realscreen.png` 18,916B + `debug.log` 669B。报告写的 “1,881 文件 / 130,574,074B（manifest 前）” 是跨状态混搭（见 m3）。
- zip 内无 `__pycache__`/`.pyc`、无字体（.ttf/.ttc/.otf）、无 docs/tests、site-packages 仅 4 项（PIL、pillow-12.1.1.dist-info、unicorn、unicorn-2.1.4.dist-info）；无 PyInstaller。
- soak：6/18/60 采样、全部 alive、4 窗每次；`bounds_stable=true`、`all_bounds_in_workarea=true`；`auto_updates=auto_update_samples=6/18/60`；WS 193.24→194.22/194.63、193.54→194.82/194.99、193.09→194.82/194.86；Private 165.98→166.98/167.29、166.81→167.33/167.62、165.86→167.09/167.27；CPUΔ 1.55/6.41/20.17s；handles 491–494；GDI 204–210；exit_code=0。与 m113 §3.2 表完全一致。
- 窗界（GetWindowRect）：main [8,8,1050,1332]、float [1061,7,529,447]、body [1061,668,804,319]、controls [1579,7,601,665]；与 m111 的 CUA 可见窗 (15,8,1036×1325)/(1068,7,515×440)/(1068,668,790×312)/(1586,7,587×658) 相差 ~7px，正是 m113 已写明的不可见边框口径；work=2560×1392。
- 独立确认：pythonw detached/no-stdio `run_ui.py --ui-info` rc0、`--ui-info --ui-scale 9` rc2；便携目录下 `unicorn`/`PIL` 实际从包内 `Lib/site-packages` 加载（非用户 site）。

## 2. Major

### M1（Major，测试证据不实）pythonw None-guard 测试用 `capture_output=True`，子进程 stdout 不是 None；旧代码也能过
- 位置：`tests/test_c4_tooling.py:88-98`（:92/:96 `capture_output=True`）；相关声称：`_analysis/m113_v35_c4_package_soak.md:10,39`、`docs/PENTAX-K3II-当前入口-v35.0-2026-12-20.md:92`、`docs/...最终验收...:61`（“pythonw 无控制台 guard”“测试覆盖”）。
- 为什么：pythonw 只有在**没有有效 stdio** 时 `sys.stdout is None`；`capture_output=True` 给子进程建了管道。实测（console python 驱动同一 pythonw）`sys.exit(7 if sys.stdout is None else 3)`：capture_output → rc3（**非 None**）；`DETACHED_PROCESS|CREATE_NO_WINDOW` 且不重定向 → rc7（**None**）。把旧首行 `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` 原样喂给 pythonw：capture_output 下 rc0，detached 下 rc1。即该测试在修复前也会通过，**不锁该 guard**。
- 实测修复本身是对的：detached/no-stdio pythonw `-B run_ui.py --ui-info` rc0；`--ui-scale 9` rc2；`print` 在 stdout=None 也安全。
- 建议：新增无 stdio 用例：子 console-python 用 `subprocess.run([pyw,'-B','run_ui.py','--ui-info'], cwd=ROOT, creationflags=subprocess.DETACHED_PROCESS|subprocess.CREATE_NO_WINDOW, timeout=60)`（**不要** capture，靠返回码断言）→ rc0；非法 scale 同法 → rc2。保留现有管道测试（它实际测的是 pythonw+管道）。同时把 m113/入口中“pythonw 无控制台 None guard 已测试覆盖”改为上述口径。

### M2（Major，PASS 条件缺口）`summarize` 的“窗口数”检查只对首个非空样本生效；`windows=[]` 的采样被静默排除
- 位置：`tools/ui_soak.py:133-137,144-148,156`；测试 `tests/test_c4_tooling.py:38-60` 未覆盖。
- 为什么：`diagrams = [s['windows'] for s in samples if s.get('windows')]` 把空窗样本从 `diagrams`/`window_counts` 整体丢掉；`len(base) != expected_n` 只检查 `diagrams[0]`。因此中途某个 alive 采样若窗口枚举为 `[]`（短暂隐藏/枚举失败），`window_counts` 少一项，而 `bounds_stable`、`in_work`、窗口数全部照过、仍可 PASS；首个采样为空时 `base` 后移也照过。`window_counts` 目前只是记录，不参与判定。
- 本轮三份 JSON 的 `window_counts` 确为 4×6/18/60，当前数字不受影响；但这是验收判定实现的缺口，合成 `[4窗, windows=[] alive, 4窗同前]`（auto 满足时）会被当前 `summarize` 判通过。
- 建议：每个 sample 都要求 `len(windows)==expected_n`、`alive==True`；不再过滤空窗；`window_counts=[len(s['windows']) for s in samples]` 参与判定；`in_work`/`bounds_stable` 对全部样本（含空窗）算；补“中途缺 1 窗/整段空窗/首采样空窗”的合成测试。

### M3（Major，破坏性安全）`--replace` 只拒 repo 根与盘符根，父目录等仍会被 `rmtree`；`--zip` 对已有任意路径无条件 `unlink`
- 位置：`tools/build_portable.py:97-103,178-186`（:101 仅 `out==repo`/`out==anchor`，:102 `shutil.rmtree(out)`，:180 `zip_path.unlink()`）。
- 为什么：`--out F:\gfx100s-emulator --replace` 被允许，会删掉整个 workspace（repo 的父目录）；`--out <任意用户目录> --replace` 也允许。`repo` 未 `resolve()`：从仓库内以 `--repo . --out . --replace` 运行时，`out.resolve()` 是绝对路径、`out == Path('.')` 为 False，`rmtree` 会删仓库后在该处重建空目录。另外 `--zip` 指向已存在任意文件（例如 `README.md`）会先被 `unlink` 再写 zip。`tests/test_c4_tooling.py` 未覆盖 `--replace` / `--zip`。
- 建议：`build()` 入口 resolve `repo`；只允许 `out` 在 `repo/_analysis` 下（或已有 `PORTABLE_MANIFEST.json` 标记的目录）才可递归删除，拒绝 `out` 是 repo 自身、祖先或无关目录；`--zip` 只接受 `.zip`，已存在同样要求显式 `--replace` 并禁止指向 repo 源树；补不实际删除的路径校验单测。

## 3. Minor

1. **m1 `auto_update_samples` 阈值与注释/“连续”措辞不一致**：`tools/ui_soak.py:152-155` 注释称“每个采样间隔都观察到写盘才算 auto 连续”，实现却 `auto_samples < max(2, len(samples)-2)`，允许最多缺 2 个采样仍 PASS；m113:49 写明了 ≥N−2，但 “auto 连续” 的表述更强。本轮 6/6、18/18、60/60 满足全中，无夸大；建议要么收紧为 `== len(samples)`，要么把注释/文案统一成 N−2，并在 `tests/test_c4_tooling.py` 补边界（2/6 通过/4/6 即过）测试。另首样本可能把启动抓帧计入（m113 已提“最多占首采样一次”），建议称“每采样点帧文件变化 N/N（含启动抓帧首样本）”。
2. **m2 采样 metrics 缺失不导致失败、Win32 查询返回值未检查**：`ui_soak.py:127-131,149` 只要求存在至少一个非空 metrics 样本；某 alive 采样 `metrics=None` 会被排除而不 fail。`proc_metrics`（:68-88）未检查 `GetProcessMemoryInfo/GetProcessTimes/GetProcessHandleCount/GetGuiResources/OpenProcess` 的返回值，API 失败时会留下 0 值样本（甚至 PASS）。本轮三份数据 metrics 全有、值合理。建议失败条件加“每个 alive 采样 metrics 非空且 >0”，并检查 API 返回。
3. **m3 目录数字跨状态混搭**：`_analysis/m113_v35_c4_package_soak.md:25`、`docs/...当前入口...:90`、`docs/...收口...:120`、`docs/...最终验收...:58`、`README.md:7` 写 “1,881 文件 / 130,574,074 B（manifest 前）”。实际：manifest 前 1,880 / 130,574,074；写 manifest 后（zip 快照）1,881 / 130,596,662；构建后运行过的目录现为 1,883 / 130,616,247（多 `frame_realscreen.png`+`debug.log`）。建议改写为 “manifest 前 1,880/130,574,074；zip 1,881/130,596,662（含 manifest）”，或只引 zip 的 1,881 文件。
4. **m4 许可文本不自洽**：`tools/build_portable.py:145` 的 PORTABLE_README 称 “CPython/Tcl-Tk/unicorn/Pillow 各自许可随其 dist-info/LICENSE 文件”，但 zip 里 unicorn-2.1.4.dist-info **没有 LICENSE 文件**（只有 METADATA 的 `License: BSD License` 字段，manifest 的 licenses_metadata 也只取 METADATA 行）；Tcl 侧仅有 `tcl/tk8.6/license.terms`（无单独 Tcl license 文件）；Pillow 的 LICENSE 与 CPython LICENSE.txt 有。m113:28 的“许可元数据…非法律意见”是准确的。建议补 unicorn 完整 BSD 文本（及 Tcl license.terms）或在 README 改成“仅元数据，未附全文”，并注明未发布。另 `_license_for`（:74-80）读 `sys.base_prefix` 而非 `--python-prefix`，自定义前缀时元数据可能来自错环境。
5. **m5 `--check-only` 在缺 p0_image 的检出上直接 FileNotFoundError**：`tools/build_portable.py:69` 的 `(repo/'_analysis'/'p0_image.bin').stat()` 无存在性保护（`add()` 本可记录 missing）。`plan_groups`/check-only 本应报告缺失，实际在生成 plan 前崩栈（我用不存在 repo 调 plan_groups: `FileNotFoundError ...p0_image.bin`）。建议用条件 size（缺失记 None/missing），并让 check-only 输出 required-asset 缺失，而不仅是 build 时 SystemExit。
6. **m6 便携“不依赖宿主 site-packages/PYTHONPATH”的验证不闭环**：便携 python 的 `site.ENABLE_USER_SITE=True`，`sys.path` 含 `C:\Users\16454\AppData\Roaming\Python\Python313\site-packages`（在本机用户 site 中，排在包内 `Lib/site-packages` 之前）；本机用户 site 恰好没有 unicorn/PIL，实际 import 仍来自包内，所以现有结果有效。但 `--verify` 只清 `PYTHONPATH`（:164），未 `-s`/`-I`/清 `PYTHONHOME`，`run_portable.bat`（:125-133）也不清 `PYTHONPATH` 或设 `PYTHONNOUSERSITE`。宿主用户 site 有同名包时会 shadow。建议 verify 与 bat 用 `-s` 或 `PYTHONNOUSERSITE=1`（并 `set PYTHONPATH=`/`-E`），断言模块 `__file__` 在包内；并把“仅本机、用户 site 为空相关包”的限制写进 m113 的干净机边界说明。
7. **m7 文档小讹**：`docs/...当前入口...:98` 称 soak 产物 “（本地 ignored）”，实际 12 个 `_analysis/soak_v35/*` 已随 266df44 入库（`git ls-files` 12 项），只有 `_analysis/refs/` 是 ignored；应改“已入库（refs 便携产物才 ignored）”。另 `docs/...最终验收...:51` 仍是 C2 表里的“未做 C3 真实输入/C4”，与下文新增 C3/C4 节并存，建议注明“C2 时点”或更新，避免读来自相矛盾。
8. **m8 初轮 30s JSON 与现 schema 同名 `ui-soak-v1` 但 summary 字段不同**：`_analysis/soak_v35/ui_soak_30_initial_metric.json` 的 summary 无 `auto_update_samples`，fail_reasons 为旧串 `auto frame updates too few: 0`（现行 `summarize` 输出 `auto frame writes not sustained...`）。保留失败原记录值得肯定；但同 schema 名会让下游按新字段读取报错/误读。建议给初轮加 `metric_version`/改 schema 后缀并在 m113 标注；旧 artifact 无需改写数据。
9. **m9 C4 单测名/覆盖**：`tests/test_c4_tooling.py:38-60` 名为 `..._csv_contract` 但全文未读/写/断言 CSV，也没测窗口数/自动阈值边界（对应 M2/m1）；`test_portable...` 断言 `pyinstaller_available is False`（:74）是宿主事实、装过 PyInstaller 就红（测试应测脚本不调用/不依赖 PyInstaller，而非断言环境没有）；`build()` 的 verify/manifest/--replace/zip 全路径无单测（构建成本高可理解，至少加 make-manifest 小单元/临时目录用例）。建议拆正名、补 CSV 行数/表头/含 auto 边界断言。

## 4. Nit

- **N1** `tools/ui_soak.py:17-19,47,54,69-79` 等 Win32 调用未设 `argtypes/restype`，默认 c_int 处理 HWND/HANDLE；本机句柄值小、实测正常，但改显式 `wintypes.HWND`/`HANDLE` 更稳。
- **N2** `ui_soak.py:288-292`：`exit_code=None` 被视作 OK；若 `close_proc` 的 terminate→wait 超时→kill 后 `poll()` 仍 None，可能 PASS。建议要求必须 ==0（并 kill 后 wait）。三份实测 exit_code=0。
- **N3** `ui_soak.py:230-234,299-301`：同一 `--out` 前缀无提示覆盖既有 json/csv/log；建议默认拒覆或 `--replace`。
- **N4** `README.md:7` 汇总用 “WS 193.3→194.8 / Private 166.8→167.1” 等多轮混写的约数（与 m113 表精确首末不同），建议改用区间（193.09–194.99 / 165.86–167.62）或直接指 §3.2 表。
- **N5** `ui_soak.py:43-61` 注释/报告称枚举 “TkTopLevel”，实际过滤是“同 PID + 可见 + 宽高>50”的任意顶层窗；本进程仅 4 个 Tk 窗所以结果没错，建议文案改为“本进程可见顶层窗（实测为四 TkTopLevel）”。
- **N6** `build_portable.py:125-133` 生成的 bat 为无 BOM UTF-8 且含中文 `rem`；非中文代码页 cmd 的解析行为未验（也未双击）；可改 ASCII 注释/`chcp 65001` 或加 BOM。此项已由“未双击 bat”边界覆盖。
- **N7** `tests/test_c4_tooling.py:93,97` 每次 pythonw 调用 timeout=30s；全量 gate 并行/慢盘时略紧，建议 60s（与 M1 新用例一致）。
- **N8** zip 非字节可复现（文件 mtime 进入 zip、manifest `created_utc`/`verified_commands` 绝对路径；现 zip 内 mtime 约 2026-02-03–2026-12-20），文档也没有声称可复现，**SHA 只对应该次产物**；建议勿把它当“可复现构建”收据，若需则使用固定 mtime 并去时间戳。

## 5. 已核过、不构成问题（含诚实性评价）

- **C3 负结果保留且未绕过**：`_analysis/m112_c3_real_input.md` 与 `_analysis/m112_c3_input_probe.log`（473B，仅 START+LAYOUT）一致；`_analysis/refs/v35_c3_input.log` 同 473B；无 handle_key/画面变化，`FOREGROUND_DENIED` 未重试/未用 SendInput 脚本绕过；“真实输入未验证”在 m112/入口/收口/验收/README 均写明，未冒充通过。
- **未发布/不干净机/未双击 bat/未真实点击**：m113:3,40,67、入口:92、收口:131、验收:59,63 均明确；m113:68 明写不外推小时级无泄漏、仅本机 96DPI 单屏 origin 四窗 auto；没有出现“无泄漏/真实可操作”越界宣称；soak 段 “不证明菜单真实点击可操作” 明确。
- **PyInstaller**：`find_spec` false，manifest false，未安装；文档明确“未安装/未使用/非 PyInstaller、非 embeddable、无 exe”，未误称。
- **Win32 结构**：RECT 4×c_long（Windows c_long=32bit）正确；PMC 字段序/大小（cb=sizeof）正确；FILETIME/GetProcessTimes(kernel,user) 正确；OpenProcess 句柄在 `finally` CloseHandle，无其它需关句柄；EnumWindows 回调返回 True；关闭走 WM_CLOSE→5s→terminate→wait 3s→kill；三份 exit_code=0 说明这次是正常关闭。句柄 491–494 / GDI 204–210 有波动无单调增长，与“平台期、未见持续增长”相符。
- **文档口径**：GetWindowRect 含不可见边框、较 CUA 可见 bounds 略大已在 m113:48,60 与入口:97 写明且值可对上；并非把两套 bounds 混为一谈。
- **soak 数据本身**：window_counts 6/18/60 组全 4；`bounds_stable`/`in_work` 真；auto 计数与 JSON/CSV 一致；CSV 与 JSON 采样数一致（6/18/60），CSV 列含 t_s/alive/window_count/titles/bounds/working_mb/private_mb/cpu_s/handles/gdi/user_objects；UTF-8 标题正常（控制台乱码只是代码页）；每 log 两行（unicorn 寄存器 warning + 已打开虚拟界面）。
- **改动范围**：commit 仅改 run_ui.py 的 stdout/stderr 引导段 + 新增 tools/tests/docs/数据/截图；未改 k3ii/固件/镜像/检查点/引擎；zip 中已排除 docs/tests（check-only 的排除 note 与 zip 实检一致，且 Python 3.13 该安装的 stdlib 无内嵌 test 子目录，只有顶层 test 已排除）。

## 6. 建议收尾顺序

1. 先修 M1（改无 stdio pythonw 用例并改三处“已测试覆盖”文案）与 M2（逐采样窗口数参与 fail）+ 边界测试；这两处不动产品逻辑，改动小。
2. 修 M3 安全校验（resolve repo、限定 out、zip 路径保护）并加单测。
3. m3/m4/m7/m8 文案与许可修正（报告数字、ignored 口径、初轮 schema、许可文本说明）。
4. 其余 Minor/Nit 可按时间取舍；不改数据本身。修完请重跑 C4 相关测试与最终 gate/clean-clone 并回填 m113 §6。

---

## §addendum · 70db64a 复核（M1–M3 闭环；0 Blocker / 0 剩余 Major）

> 只读复核 `266df44→70db64a`（10 files，+294/−71）；未改代码/测试/文档/数据，未跑 pytest/gate（lead 重跑中）；独立复算 zip/manifest、用加固 summarize 复算原 soak 样本、便携 `-sE` sys.path 探针、pythonw 双流 None 探针。
> 上轮报告已随 70db64a 入库：`git diff 266df44 70db64a -- _analysis/m113_review_v35_c4.md` 为**纯新增 80 行、无删行**（无 addendum）；我未改其正文，本 §addendum 为追加。

### 结论

- **M1、M2、M3 均闭环；0 Blocker、0 剩余 Major。** 该 commit 未改 `run_ui.py` 产品逻辑，只改工具/测试/文档/数据口径。
- 独立复算（新最终产物）：plan **1,878 / 130,578,184B**；目录 manifest 前 **1,881 / 130,580,267B**、含 manifest **1,882 / 130,605,051B**；zip **43,038,909B**、SHA-256 `e4f99069f672501b09c4a3873cef3094d1a4a396520fea067e964276f2885765`、**1,882 entries**、testzip None、解压总字节 130,605,051；zip 内 `_analysis` 仅 `p0_image.bin`，无 `frame_selfcheck_*`/`debug.log`（`k3ii/ui/frame_cache.py` 属正常代码，非产物）；`verify_ok=true`，verified_commands **3 条 `-sE -B` 全 rc0**（import、ui-info、selfcheck）。
- 用加固后的 `summarize` 对 30/90/300 原样本复算：**全 PASS**、`fail_reasons=[]`、`window_counts` 全 4、auto 6/18/60、samples 6/18/60、alive_end True（未重跑长稳；原样本文件未改）。
- 便携 `-sE -B` 独立探针（投毒 `PYTHONPATH=C:\nonexistent_poison_path`）：`ENABLE_USER_SITE=False`、`sys.path` 无 user-site、无 poison 项，rc0。

### M1 — 闭环（测试真的进入 None guard）

- 新 `tests/test_c4_tooling.py:100-138`：用 `DETACHED_PROCESS|CREATE_NO_WINDOW`、`stdin/stdout/stderr=None` 的 pythonw 包装器，先写 sentinel `out_none`/`err_none`，再 `runpy.run_path(run_ui.py, run_name='__main__')`（`sys.argv=['run_ui.py','--ui-info']`）与 `run_ui.main(['--ui-info','--ui-scale','9'])`；断言 sentinel 均 True、rc1=0、rc2=2。旧 `capture_output` 路径已删。
- 我独立复核：detached 无重定向下 `sys.stdout is None and sys.stderr is None` 为真（rc0），`capture_output=True` 下为假（rc5）；`run_ui.main` 确有 `argv` 参数（run_ui.py:124）；detached pythonw 跑真实 `run_ui.py --ui-info` rc0、`--ui-scale 9` rc2。lead 报 sentinel out_none/err_none=true 与我的探针一致（我未再跑 pytest）。闭环。

### M2 — 闭环（窗口数/存活/metrics/auto 判定加固）

- `tools/ui_soak.py:133` `diagrams=[s.get('windows') or [] for s in samples]` 保留空窗；:146 任一 `alive=False` fail；:149 任一采样窗数≠期望 fail；:153-154 存活采样 metrics 缺失 fail；:160 auto 阈值 `max(2, len(samples)-1)`；`:156` `window_counts` 含全部样本。
- 新测试 `tests/test_c4_tooling.py:61-73` 覆盖：中途空窗（`window_counts == [1,0,1]` 且 fail）、metrics None fail、N=2 2/2 过、N=3 2/3 过而 1/3 不过、2 采样 1/2 不过。原 30/90/300 样本复算全 PASS（6/18/60，全中 4 窗）。闭环。
- 仅余文案：`_analysis/m113_v35_c4_package_soak.md:50` 还写 `auto_update_samples ≥ 样本数−2`，与 :52 的 N−1、代码 :160 不一致（见下 R1，不阻断）。

### M3 — 闭环（破坏性路径保护 + 缺资产报错 + 测试）

- `tools/build_portable.py:100-131`：resolve repo、校验 run_ui、拒 repo 根/其父/盘符根、拒 `--zip` 在 out 内；`--replace` 仅允许 `PORTABLE_MANIFEST.json` schema=`portable-build-v1` 目录或空目录；既有 zip 需同名 manifest；:234-248 改 `.tmp`+`os.replace`；`plan_groups` 缺 p0_image 抛明确 SystemExit（:47-49）。
- 新 `tests/test_c4_tooling.py:141-164` 覆盖：任意非空 victim 不删、repo 根/父/盘符根拒绝、任意既有 zip 不覆盖、zip 在 out 内拒绝、缺 p0 check-only 明确报错。代码静态核对+独立复算通过。闭环。

### 仍余 / 新见（均 Minor 或 Nit；不阻断）

1. **R1（Minor，文档残留）** `_analysis/m113_v35_c4_package_soak.md:50` 仍写 `auto_update_samples ≥ 样本数−2`，而代码 :160 已是 `max(2,N−1)`（:52 已改 N−1）；统一为 N−1/“最多 1 个边界未命中”。
2. **R2（Minor，前 m2 部分）** `ui_soak.py:153-154` 只拦 `metrics` 缺失（None/空），未拦 `proc_metrics`（:68-88）Win32 查询返回值未检查造成的“非空全 0/错值”；`GetProcessMemoryInfo/GetProcessTimes/GetProcessHandleCount/GetGuiResources` 失败时仍可能有非空 dict。建议校验返回值并拒 working_mb<=0/handles<=0 的样本。
3. **R3（Minor，前 m4 部分）** `tools/build_portable.py:174` 的 PORTABLE_README 仍写“CPython/Tcl-Tk/unicorn/Pillow 各自许可随其 dist-info/LICENSE 文件”，与新增 NOTICES（unicorn 无独立 license 文本；Tcl 实际仅随 Tk `license.terms`）矛盾；请把 README 那句改为指向 `PORTABLE_THIRD_PARTY_NOTICES.txt`/“unicorn 仅元数据、再分发需补 BSD 全文”。
4. **R4（Minor，安全顺序）** `build_portable.py:109-122` 先 rmtree/rmdir 旧 out，之后 :123-131 才校验既有 zip/其 manifest。故 `--replace` + 一个无效的既有 `--zip` 会先删掉原本有效的旧 out 再报错；应把全部拒绝校验前置（先 preflight 完再删）。测试场景 3 用不存在的 new_out，未捕获此序。
5. **R5（Minor，新增临时文件）** `build_portable.py:234,240-243,246-248` 的 `<zip>.tmp` / `<zip>.manifest.json.tmp` 为可预测名，先写后删/替换且不检查旧存在；若无关同名文件已存在会被覆盖/删除。建议 `tempfile.mkstemp(dir=...)` 唯一临时名并只清理本次创建的。
6. **R6（Minor，前 m9 残留）** `tests/test_c4_tooling.py:38-73` 名称 `..._csv_contract` 仍无任何 CSV 断言；:87 仍断言 `pyinstaller_available is False`（宿主事实、装过 PyInstaller 即红）；`build()` 的 verify/manifest/清理路径仍无单测。
7. **R7（Nit）** `docs/PENTAX-K3II-最终验收-v35.0-2026-12-20.md:51` C2 表仍写“未做 C3 真实输入/C4”（历史行，无“C2 时点”注）；`_analysis/m113_v35_c4_package_soak.md:23` 标题“最终构建 2026-12-20 02:54”与 :26 的“03:18”不一致；`docs/PENTAX-K3II-自主推进-v35.0-2026-12-20.md:34,55` 保留旧 43,035,454/4c0… 为 02:52 时点历史行（有 timestamp，可接受）。
8. **R8（Nit）** `-sE` 已覆盖 bat/README/verify/解包实测，但 `tests/test_c4_tooling.py:126-129` 的 pythonw 测试仍不带 `-sE`（默认 user-site 可参与 import）；建议加 `-sE` 与生产口径统一。

### 收口建议

- M1–M3 可以宣告闭环；R1–R8 为非阻断文案/健壮性项（R4/R5 建议顺手修或记录）。待 lead 的修订后 gate/clean-clone 实跑回填内容后，addendum 即可作为 reviewer 闭环记录。
