# m117 · v35.0 Post-D 加固与长稳复验（900s 四窗 soak / 120s compact 125% 四窗 soak / 便携最终重建 / 工具残余清理）

> 2026-12-20 04:16 起；基线 `a93cd68`（Phase D 最终收据；前序功能代码 `1a2db2d`）。性质：post-D 本地加固/长稳复验；**未发布/未上传/未签名**；不改固件/镜像/检查点/引擎/旧屏像素；不改变产品 UI 像素。

## 1. 动机

- Phase D 收尾后距 09:30 仍有时间；对 C4/D 遗留的**非阻断 Minor/Nit**（soak 的可见/不可见窗口边界口径、sim 工作区判据、Win32 返回值/退出码、--replace 覆盖保护、build preflight/tmp 命名/README 许可措辞/许可证前缀、doc_guard 未来时措辞盲点）做加固，并用更长 soak 与 compact 125% 组合场景做独立复验。
- 目标：只增证据与工具健壮性；若发现产品问题则如实记录/修复并重跑门禁，不掩盖负结果。

## 2. 加固内容

### 2.1 `tools/ui_soak.py`

- **DWM 可见外框**：`list_windows` 保留 `bounds`（GetWindowRect，含不可见 resize border）并新增 `visible_bounds`（`DwmGetWindowAttribute(DWMWA_EXTENDED_FRAME_BOUNDS=9)`；旧样本回退 bounds）。`bounds_stable`/`all_bounds_in_workarea` 以可见外框为准（与 CUA 可见窗口同口径）；另记 `all_getwindowrect_in_workarea` 供严格原口径核对，输出 `bounds_basis`。
- **sim 工作区判据**：`soak_work_area(args, real)`；`--sim-workarea WxH` 时 `work_area=[0,0,W,H]` 作为越界判据并在 JSON 记 `simulated_workarea=true`/`real_work_area`；非法 sim 明确 exit2；`--sim-workarea` 传给 run_ui。
- **Win32 健壮性**：显式 `argtypes/restype`（OpenProcess/CloseHandle/GetProcessTimes/GetProcessHandleCount/GetProcessMemoryInfo/GetGuiResources/DwmGetWindowAttribute）；`proc_metrics` 检查各 API 返回值与 >0 的基本内存非空，失败返回 None（由 summarize 的 metrics 缺失判 fail）。
- **退出码/覆盖保护**：要求 `run_ui` exit_code == 0（None/非0 均 fail）；`--replace` 才允许覆盖既有 out 前缀的 json/csv/log，否则启动前 exit2；`--self-test`/`--dry-run` 保持秒级。

### 2.2 `tools/build_portable.py`

- **预检顺序**：先校验 out（本工具 manifest 或空目录/显式 --replace）与既有 zip（需同名工具 manifest），全部通过后才删除旧 out；无效 zip 不再先毁旧构建目录（有单测）。
- **临时名唯一**：zip/manifest 临时文件加 PID 后缀再 `os.replace`。
- **许可/前缀**：`_license_for(..., python_prefix)` 从 `--python-prefix` 的 site-packages 读；PORTABLE_README 许可句改为准确口径（CPython LICENSE/Pillow license 已带；unicorn 仅 METADATA BSD、wheel 未附全文，见 NOTICES）；NOTICES 保留缺口/不发布声明。
- **重建**（最终）：plan **1,883 文件 / 130,609,951B**；manifest 前 **1,886 文件 / 130,612,174B**；含 manifest **1,887 文件 / 130,636,958B**（≈124.58MiB）；zip **43,053,315B（≈41.06MiB）**，**1,887 entries**，SHA-256 **`491efc7273c3e2d8141bedf4c5f9b922b2e7fc7f9c4e9bd8c36d0c1dc382ac1b`**（仅本次本机构建，非可复现构建）；tools 7 个（含 `real_input_probe.py`）；`_analysis` 仅 p0_image.bin；无 verify 产物；manifest `verify_ok=true`（import/--ui-info/--selfcheck 三条 `-sE -B` rc0）。
- **解包实测**：zip 解包新目录、故意投毒 `PYTHONPATH=C:\nonexistent_poison_path`，`-sE -B --ui-info --sim-workarea 1366x728 --ui-scale 1.25`（simulated/compact/effective1.25）与 `--selfcheck` 全 rc0、自检全部通过；临时解包目录删除。

### 2.3 `tools/doc_guard.py` + `tools/real_input_probe.py`

- doc_guard 加未来时收据措辞模式（具体见 PATTERNS；已完成措辞不误伤）并扩默认扫描至 12 文件（+本报告 m117）；当前 0 命中；坏文件测试覆盖模板/FINAL/未来时收据措辞，好文件含已完成措辞通过。
- **残项列明**：`exit_code` 主流程、`--replace` 正向、PID tmp、prefix license、README 许可句未单独单测（已有：preflight 非法 zip 保留旧 out、`--replace` 缺失拒绝、重建+解包含许可句/NOTICES/verify_ok、自测/proc_metrics/可见界合成测试；PyInstaller 断言为 bool 保持环境无关）；不声称这些主流程全自动覆盖。
- `tools/real_input_probe.py`（新；C3 后续可重复用）：真实可见 TkApp + stub Session/Bridge，README 注明的只测输入→宿主 UI 状态；日志 LAYOUT/每次 handle_key；默认 90s watchdog；不自动点击/不伪造；需用户/CUA 前台时使用。**本轮未重试 CUA 前台**（C3 仍负结果 m112），仅补可重复工具。

## 3. 长稳/组合复验

### 3.1 900s 四窗 `--auto`（默认 2560×1392，origin）

- `tools/ui_soak.py --seconds 900 --interval 5 --settle 3 --panels --auto --tag auto900 --out _analysis/soak_v35/ui_soak_900`（运行于加固前加载的旧进程；产物为旧 schema：每窗仅 `bounds`（GetWindowRect），无 `visible_bounds`/raw 诊断字段；用加固后 `summarize` 内存复算仍 PASS，未改写/重写该 JSON，保留原样为旧进程证据；raw GetWindowRect 旧四窗全在 2560×1392 work）。
- **PASS**：180 采样，alive 全程；4 窗 ×180；bounds 稳定/在 work（旧口径 GetWindowRect 全在 work：main[8,8,1050×1332]/float[1061,7,529×447]/body[1061,668,804×319]/controls[1579,7,601×665]）；auto_updates=180、auto_update_samples=180；exit_code=0。
- 资源：WorkingSet 首→末/最高 **193.08→195.14 / 195.26 MiB**；Private **166.16→167.19 / 167.43 MiB**；CPU Δ **60.61s**；句柄 488–494；GDI 204–210。产物 `_analysis/soak_v35/ui_soak_900.{json,csv,log}`（入库）。
- 解读：15 分钟四窗 auto 下内存从约 193→195MiB 后平台（与 30/90/300s 同量级），句柄/GDI 稳定；不外推小时级无泄漏；不证明菜单真实交互（C3 负）。

### 3.2 120s compact 125% 四窗（`--sim-workarea 1366x728 --ui-scale 1.25`）——发现并厘清边界口径

- 首次用 GetWindowRect-only 判据运行：fail `window bounds left work area`；控制窗 raw `[50,25,732,708]` 底部 733 > 728 5px（其余 3 窗在界）。**原始首轮 raw-only 输出文件随后被 `--replace` 重跑覆盖、未入库保留**；该首轮 fail_reasons 与 raw bounds 依当时终端输出/记录转述（未再重跑 raw-only 模式）；当前 `ui_soak_compact125_120.json` 为可见界判据重跑产物，其中仍保留 raw `bounds` 与 `all_getwindowrect_in_workarea=false`。
- **CUA 可见窗口实测**（只读 getWindows）：main `(165,8,1036×704)` → 右1201/底712；float `(9,2,623×470)` → 右632/底472；body `(33,26,948×320)` → 右981/底346；controls `(57,25,718×701)` → 右775/底726。**全部可见窗口在 1366×728 内**；DWM ExtendedFrame 值 `[165,8,1036,704]/[9,2,623,470]/[33,26,948,320]/[57,25,718,701]` 与 CUA 完全一致。结论：5px 是 GetWindowRect 的不可见 resize border（raw 732×708 vs visible 718×701），不是可见窗口越界/布局回归；原 C2 可见 bounds 声明成立。
- 加固 soak 使用 DWM 可见外框判据后重跑 120s：**PASS**：24 采样、4 窗×24、auto 24/24、bounds 稳定可见在 sim 工作区 1366×728；`all_bounds_in_workarea=true`（visible）、`all_getwindowrect_in_workarea=false`（raw 控制窗底733，如实保留）；exit_code=0。资源：WS 193.16→194.66/194.67 MiB；Private 165.93→167.08/167.17 MiB；CPU Δ7.13s；句柄491–494；GDI206–208。产物 `ui_soak_compact125_120.{json,csv,log}`（入库）。
- 诚实边界：compact 四窗在 1366×728 下走级联、面板互相覆盖且压主窗（C2 已知并声明）；sim workarea 是显式模拟；soak 不发真实输入。

## 4. 测试/收据

- 测试计数保持 **684**（源 def 670；22 UI focused 181；C4 5 + D 6）；加固扩展既有用例：`test_soak_self_test_and_dry_run`（sim workarea 合法/非法、既有输出未 --replace 拒绝）、`test_portable_safety...`（旧构建目录+非法 zip 预检顺序保留旧目录）、`test_doc_guard...`（收据模板/未来时措辞；好文件含已完成措辞）；`test_c4_tooling.py` 自测/解包不受影响。
- 收据：加固提交 `2a3759b` 全量 gate **684 passed, 0 skipped, 1 warning in 359.19s**（pytest 359.8s；verify_all 18.9s；verify_lv 10.1s；consistency 0.7s；四项 389.4s；AV149；exit0 @04:47:13；`_analysis/m118_gate_v35_e_2a3759b.txt`）。

## 5. 提交与最终门禁/收据

- 加固提交：`2a3759b`（Post-D 加固与长稳；上列 gate **684 passed, 0 skipped, 1 warning in 359.19s**；四项 389.4s；AV149；exit0 @04:47:13；`_analysis/m118_gate_v35_e_2a3759b.txt`）。
- **reviewer-v35-e 初轮**（`_analysis/m118_review_v35_e.md`）：**0 Blocker / 2 Major / 4 Minor / 3 Nit**：M1 C4 历史与 post-D 当前 artifact 数字混写；M2 doc_guard 未扫 m117 且含未完成措辞；Minor/Nit 为旧 schema/残项列明/首轮 raw-only 输出覆盖/入口注记/CHANGELOG 残留/索引 C4 行等。
- **修复提交 `7f5f9a2`**：doc_guard 扩至 12 文件含 m117、加未来时/本轮未完成措辞模式与测试（坏文件命中；好文件已补录/已回填不误伤）；m117 实填 2a3759b 收据与披露；M1 恢复 C4 历史 plan1878/pre1881/post1882/zip43,038,909/e4f99069… 与 Post-D 当前新值分离；m113:97/m115 注记、索引 C4 行、CHANGELOG 残留、visible_bounds vs raw 合成测试等；测试计数仍 684/源 def 670。
- **7f5f9a2 全量 gate**（2026-12-20 04:56:35 本机）：`_analysis/m118_gate_v35_e_7f5f9a2.txt`：**684 passed, 0 skipped, 1 warning in 358.26s**（pytest 358.8s；verify_all 18.7s；verify_lv 10.3s；consistency 0.6s；四项 **388.5s**；AV149；exit0）；`m118_gate_v35_e_final.txt` 与 7f5f9a2 日志同文（SHA 前缀 C8F343F6…；旧 2a 日志 SHA 75A96D2C… 另存区分）。
- **reviewer-v35-e addendum-1（7f5f9a2）**：M2 闭环；M1 余 3 文件残留（README:369/CHANGELOG:26/验收:58 仍 1,882/130,636,958B 与 e4f99069…8543b）。
- **文档/注记修订提交 `9f40621`**（父 7f5f9a2；仅 docs/报告，无工具/测试改动）：3 处改 **1,882/130,605,051B**、**e4f99069…f2885765** 并全文 grep 清零；README Phase D 历史 11 文件恢复、Post-D 12；入口 C4 历史仅 m113；900s 旧 schema（每窗仅 raw bounds，无 visible_bounds/raw 字段；加固后 summarize 内存复算 PASS 未改写 JSON）在入口 §10/验收/m117 注明；m117 列明残项（exit_code 主流程/--replace 正向/PID tmp/prefix license/README 许可句未单测；PyInstaller 断言 bool；preflight 负例与重建+解包覆盖许可/verify）。
- **reviewer-v35-e addendum-2（9f40621）**：**0 Blocker / 0 剩余 Major；M1、M2 均闭环**；仅余非阻断 Nit（本节收据未写/验收未复述不外推——本提交补写；日志位于 gitignored `_analysis/*.txt` 与 m116 先例一致）。
- **辅助/无字体（HEAD 9f40621）**：verify_evening / selfcheck / demo --fast 全 exit0（`m119_verify_e.txt`/`m119_selfcheck_e.txt`/`m119_demo_e.txt`）；无字体 **204 passed, 5 skipped in 21.63s** exit0（`m119_nofont_e.txt`；22 UI focused+C4 5+D 6+session17=209 exec，5 skipped）。
- **clean-clone（HEAD 9f40621，04:57:40–04:58:48）**：`_analysis/refs/clean_clone_e_final.zip` **10,768,969 B**；`_audit_cleanclone_e_final`+2 资产；**tracked 4104 / initial 4106**；collect **684（1.81s；exit0 2.2s）**；selfcheck 3.0s；focused（22 UI+C4 5+D 6）**192 passed（22.1s）**；fast gate **30.3s**（verify_all 19.2 / verify_lv 10.4 / consistency 0.6；四项 30.2s；exit0）；demo 10.7s；全 exit0（`_analysis/m119_clean_clone_v35_e_final.txt`）。clone 在 9f40621 时不含 addendum-2（随后 docs 提交纳入）；门禁 7f5f9a2 与 clone 9f40621 的代码/测试/doc_guard 完全相同，9f40621 仅文档/注记。
- **收尾文档提交**（本提交）：m117/入口 §10/收口 §12/验收/README/清单/索引/进度写 7f5f9a2 gate 与 9f40621 clone/辅助/addendum-2 完成态收据；验收 Post-D 表复述“不外推小时级”；clean HEAD 本机实跑 `doc_guard`（12 文件 0 命中）、`ci_local --layer docs`、`release_check --strict --portable-zip <当前 zip>` 见入口 §10 收尾行；tracked 保持 4104（无新文件）。**未发布/未上传/未签名/无 tag/无 remote**；C3 仍未验、便携未在无 Python 干净机/非 Windows/未双击 bat、真实 DPI 未测、unicorn 许可文本缺口、AV149 未消、soak 不外推小时级/多主题/真实菜单交互。
