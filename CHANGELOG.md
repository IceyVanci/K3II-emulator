# Changelog · PENTAX K-3 II 固件模拟器

> 当前版本 **35.0.0**（2026-12-20）。**状态：未发布（unreleased）、未公开分发、未签名、未打 tag、无 remote**；本地评估与收口证据见 [入口](docs/PENTAX-K3II-当前入口-v35.0-2026-12-20.md)、[发布前清单](docs/PENTAX-K3II-发布前清单-v35.0-2026-12-20.md)。所有 UI 路线均为宿主演示/近似版式/示例值，不冒充真机/固件像素。

## [35.0.0] - 2026-12-20（未发布 · release-candidate evidence only）

### Phase B · 宿主演示菜单 P2（m108）
- `k3ii/ui/hostmenu.py` 扩为手册 Menu List 印刷 p.20–26（PDF p.22–28）5 类 14 页签：Rec. Mode A1–A4（HDR Capture 组3、Live View 6 含 Composition Adjust.、E-Dial Programming 13 等）、Playback B1、Movie C1、Set-up D1–D4（D1 LCD Display 组）、Custom Setting E1–E4；91 顶层 + 60 组内行。
- 根页 4WL/4WR 跨页签、4WU/4WD 选行、4WOK 进可调 Image Capture Settings（3 HostParams + PEF 示例）或只读页；Playback 内 MENU→B1 并恢复 page/caption/movie；只读 detail 不改值；panel 退出保留宿主改值后缀。`render_menu`/legend/caption 修复布局预算（req 1017×1293、CAPTION 997）；键条 13 键 7+6 不变。
- 文档/证据：`m106`、`m108`、`m108_review_v35_b.md`；截图 `docs/images/k3ii-v35-menu-*.png`；最终 gate `c639601` 648 passed/385.76s；clean-clone 全过；reviewer addendum 0 Blocker/0 新 Major。

### Phase C1 · 宿主视口/工作区/DPI 诊断基础（m110）
- 新 `k3ii/ui/viewport.py`（ctypes/math/os/sys/collections.abc；不加载 Tk/PIL/unicorn）：screen/work area/DPI/fit/compact/clamp/模拟工作区解析/plan_responsive/expand_client_anchor；chrome 16×40 计入 full 边界 1066×1349、fit 1024→992×712。
- `k3ii/ui/__init__.py` PEP 562 惰性导出；`run_ui --ui-info [--sim-workarea WxH]` 真不加载 unicorn/Tk/PIL/session、无资产也可返回；空/非法/孤立参数 exit2。本机 2560×1392/full/fit 1034×1293；模拟 1366×728→compact/fit 1034×672。
- 证据：`m110`、`m110_review_v35_c1.md`；C1 最终 `b28ad24` gate 658 passed/438.28s；C1 初始 `d8cf23c` 657 为历史；reviewer addendum M1/M2 等闭环。

### Phase C2 · 响应式主窗 + 安全面板排布 + `--ui-scale`（m111）
- `viewport.plan_responsive`；`TkApp` 仅响应式模式按工作区 fit/定位、compact 建 Canvas+纵/横滚动宿主（控件父级 `_parent`）、`--ui-scale auto|0.75..2.0` 设 Tk scaling（close 恢复）、`--realscreen --sim-workarea` 模拟标注标题/状态。
- 新 `k3ii/ui/panel_layout.py`：pack_region/plan_panel_positions（anchor∩work 可见交集、逐窗在界/不压窗、tile_right/left/work/cascade、负 gap/重复 id 拒绝）；`arrange_panels` 工作区 2D 打包（真实 2560×1392 下 main(15,8,1036×1325)/float(1068,7,515×440)/controls(1586,7,587×658)/body(1068,668,790×312)，全在 work 无叠）；`open_panel` 保存位置 clamp 仅响应式；M4 滚轮绑定 `"break"`+root guard。
- 证据：`m111`、`m111_review_v35_c2.md`；初轮 `95cbde6` 670/435.67s；复核修复 `94b282e` gate **673 passed/351.74s/四项383.5s/AV149/exit0**，clean-clone 全过；截图 `k3ii-v35-c2-*.png`；M1–M4 全部闭环、0 剩余 Major。

### Phase C3 · 真实系统输入 smoke（负结果，未绕过；m112）
- CUA 可见探针：后台 `win.click` dispatched 但 Tk 无 handle_key/画面变化；`app.activate()` 被 Windows `FOREGROUND_DENIED`；未绕过/未用脚本伪造输入/未重试。真实 SendInput/UIA 本会话未验证，不冒充通过；需用户将窗口置前重跑。日志 `_analysis/m112_c3_input_probe.log`；报告 m112。

### Phase C4 · 便携评估 + UI soak + 工具（m113）
- 新 `tools/build_portable.py`：实际构建离线完整 CPython 3.13.12+Tcl/Tk+unicorn 2.1.4+Pillow 12.1.1 目录/zip（非 PyInstaller、非 embeddable；PyInstaller 未安装）：plan 1,878/130,578,184B；目录 manifest 前 1,881 文件/130,580,267B、含 manifest 1,882/130,605,051B；zip 43,038,909B（1,882 entries，SHA-256 `e4f99069…f2885765` 仅本次本机构建，非可复现构建）；`-sE -B` 隔离 user-site/PYTHONPATH；安全 `--replace/--zip`；不含 Windows 字体；`PORTABLE_THIRD_PARTY_NOTICES` 记录 unicorn wheel 无 license 文本；`p0_image.bin` 必需、`boot.k3s` 可选。
- 新 `tools/ui_soak.py`：真实四窗 `--auto` soak 30/90/300s 全 PASS（6/18/60 采样、4 窗稳定在 work、auto 6/6、18/18、60/60；WS 193.24–194.99MiB；Private 165.86–167.62MiB；CPUΔ 1.55/6.41/20.17s；句柄491–494、GDI204–210）；加固 summarize（空窗/中途死/metrics 缺失 fail、阈值 N−1）；不伪造交互。
- `run_ui.py` pythonw stdout/stderr None guard（DETACHED pythonw 真 None sentinel rc0/rc2 验证）；`tests/test_c4_tooling.py` 5 tests；便携 compact 125% 截图 `docs/images/k3ii-v35-c4-portable-compact-s125.png`。
- 证据：初轮 `266df44` 677/364.82s；复核修复 `70db64a` gate **678 passed/361.92s/四项393.5s/AV149/exit0**；无字体 198 passed/5 skipped；clean-clone 全过；reviewer-v35-c4 addendum M1–M3 闭环、0 剩余 Major（6 Minor+2 Nit 非阻断）；报告 m113 + `m113_review_v35_c4.md`。

### Phase A · 只读时间盒（E1/E2/E3 全负；m114）
- 只读加载镜像（sha256 `1b87bf35…14cfc`）/检查点（`9bbf202b…dd42`），运行前后不变；不改固件/镜像/检查点/引擎/产品代码。
- E1：P-cold 3,539,094 条 idle-wfi（2 非 tick handle20/22 mask0x80000000）；P-resume +20M/200tick=100 tick(handle128,mask0x02)+5 非 tick(handle60/mask0x80000×2, handle121/mask0x04×2, handle126/mask0x04×1)，target105/106/107=0、位图0、commit0。
- E2：C-Core 诊断 2M/20块/wall1.91s/SVC{2:1445}；里程碑与 E41 一致；服务/事件/显示/按键 PC 与内存写全 0；位图0/0/0；诊断非真机。
- E3：post 105/106/107 全 True（位图[4,1,1]/state[1,1,1]）后 +20M 仅 DPU 7,088 次 offset0x500 触发+DISPLAY_STATE 7,088；commit/layer_upload/UI14/draw/present/descriptor=0、handle0xFFFFFFFF；对照10M全0。
- 结论：m107 §4.2 全负分支 → 零补丁只读边界下 Phase A 不可解锁、止损；不声称自然出帧/真机菜单；脚本/输出 `_analysis/phase_a/`、报告 m114。

### Phase D · 工程化/发布准备（m115；不发布）
- 版本 35.0.0（`VERSION` + `k3ii.__version__`）；`tools/doc_guard.py` 占位符守卫；`tools/collect_receipts.py` 从 gate/clean-clone 日志抽数；`tools/ci_local.py` docs/fast/full 本地分层 CI；`tools/release_check.py` 只读发布前检查（版本/文档/测试数/资产哈希/doc_guard/git/跟踪安全/可选便携 zip）。
- 新增 `tests/test_d_engineering.py` 6 tests（计划 collect 684/源 def 670）；发布前清单、文档索引、m115；最终 gate/clean-clone/reviewer-v35-d 见入口收据。
- **未发布/未上传/未签名/无 tag/无 remote push**；C3 真实输入未验、C4 便携未在无 Python 干净机/非 Windows 验证、真实 125/150% DPI 未测、soak 仅本机 30/90/300s 不外推小时级无泄漏；固件自然调度未解锁。

### Post-D 加固与长稳复验（m117，2026-12-20 04:16–05:00）
- `tools/ui_soak.py`：DWM 可见外框（`DwmGetWindowAttribute(9)`）与 GetWindowRect 并记；in-work/stable 以可见外框为准并保留 raw 诊断；`--sim-workarea` 作为越界判据；Win32 显式原型+返回值检查；exit_code 必须0；既有输出需 `--replace`；`--check`/self-test 保持。
- `tools/build_portable.py`：zip 预检先于删旧 out；唯一 PID 临时名；README 许可句与 NOTICES 一致；license 元数据用 `--python-prefix`；重建当前 artifact：plan 1,883/130,609,951B、manifest 前 1,886/130,612,174B、含 manifest 1,887/130,636,958B、zip **43,053,315B / SHA-256 `491efc7273c3e2d8141bedf4c5f9b922b2e7fc7f9c4e9bd8c36d0c1dc382ac1b` / 1,887 entries**（C4 时 e4f99069… 为历史）；解包投毒 PYTHONPATH + `-sE` 全过。
- `tools/doc_guard.py`：未来时收据措辞（具体模式见 PATTERNS）纳入模式；默认 12 文件 0 命中。`tools/real_input_probe.py` 可重复 C3 探针入库（未重试前台，C3 仍未验）。
- 长稳：900s 四窗 auto **PASS**（180 采样/auto 180/180；WS 193.08→195.14/最高195.26MiB；Private max167.43MiB；CPUΔ60.61s；句柄488–494/GDI204–210）；120s compact 125% 四窗（sim1366×728）**可见界 PASS**（24 采样/auto24/24；CUA+DWM 可见 [165,8,1036×704]/[9,2,623×470]/[33,26,948×320]/[57,25,718×701] 全在界；GetWindowRect 因不可见边框超5px 如实记录为 raw=false）。
- 最终 post-D gate/clean-clone/reviewer 收据见入口 §10；未发布/未上传/未签名/无 tag/无 remote。

### Post-RC 扩展验证（m119/m120，2026-12-20 05:01–05:50）
- `tools/ci_local.py --layer full` 首次端到端实跑：**PASS 516.3s exit0**（9步 rc0；pytest_full 356.32s / verify_all 21.25s / verify_lv 10.29s / verify_evening 112.65s / selfcheck 2.87s / demo_fast 10.53s；ignored 日志 refs/ci_full_e_logs；非远端 CI 服务）。
- 1800s 四窗 origin `--auto` soak **PASS**：360 采样/auto360/360；WS 193.05→194.95/最高195.16MiB；Private最高167.76MiB；CPUΔ109.8s；句柄487–493/GDI204–209；raw bounds 稳定/在work；exit0；artifacts `_analysis/soak_v35/ui_soak_1800.*`。
- 600s 四窗 forest `--auto` soak **PASS**：120 采样/auto120/120；WS 193.45→194.96/最高195.51MiB；Private最高168.17MiB；CPUΔ35.21s；exit0；`ui_soak_forest600.*`。
- 可选 E4-lite（m120）：服务表 120×56 只读读写 watch；P-cold 读4,355/写1,256，读地址仅4真登记槽（0-based7/8/16/39）；P-resume +10M 读0写0；静态字面量0；`ASSET_UNCHANGED=True`；不改变 Phase A 全负/止损口径。
- forest 四窗 3600s 一小时 auto soak **PASS**（m123）：720采样/auto720/720；raw/可见 bounds 稳定在2560×1392；WS192.86→194.61/最高194.77MiB；Private最高167.26MiB；CPUΔ214.44s；GDI204–210；句柄487–499平台（非持续增长）；exit0；`ui_soak_forest3600.*`。
- compact125 四窗 1800s soak **PASS**（m122）：sim1366×728/scale1.25/panels/auto 30min；360采样/auto360/360；DWM可见外框稳定全在sim（main[165,8,1036×704]/float[9,2,623×470]/body[33,26,948×320]/controls[57,25,718×701]）；raw GetWindowRect 因不可见边框仍 false 如实保留；WS193.17→194.96/最高195.00MiB；Private最高167.32MiB；CPUΔ107.86s；句柄487–493；exit0；`ui_soak_compact125_1800.*`。
- 3600s 一小时四窗 origin auto soak **PASS**（m121）：720 采样/auto720/720；WS 197.00→197.87/最高198.48MiB；Private最高168.77MiB；CPUΔ217.73s；GDI204–210；句柄初始639→回落540平台（min539/max639，非增长）；raw/可见 bounds 稳定/在work；exit0；`ui_soak_3600.*`。
- C3 重试（m121，仍未验）：activate 后只读 Win32 实测探针到前台；窗口定向模拟点击不达 Tk（无 INPUT）；一次 `useSystemInput:true` 点击等待审批/交接 30s 超时未执行；未重试/未自写 SendInput/未绕过；watchdog 正常关闭无残留；真实输入仍未验，宿主演示口径不变；`m121_c3_retry.log`。
- 测试保持 684/源 def 670；不外推小时级/多主题/真实菜单交互/真实DPI；C3仍未验；未发布/未上传/未签名/无 tag/无 remote。

## 前序基线
- **v34.2**（2026-12-19，`0cfc7f9`）：uc-error 根因修复（KeyPad 保存/还原 R0–R12+LR）、host 探针加固；collect 634；仍有 149 AV 噪声为已知环境噪声。
- **v34.1**：主窗 main_size 1034×1293（外框 1036×1325）；自动刷新遇 uc-error 停 auto；collect 633。
- 历史快照索引见 [文档索引](docs/PENTAX-K3II-文档索引-v35.0-2026-12-20.md)。
