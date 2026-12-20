# PENTAX K-3 II 固件模拟器 · 自主推进 v35.0（2026-12-20 长程目标）

> 用户授权：根据 [长期自主完善计划 v35.0](PENTAX-K3II-长期自主完善计划-v35.0-2026-12-19.md) 自主推进，持续到本机时间 **2026-12-20 09:30:00 +08:00** 后收尾总结；不提前停止。
> 开工时间（本机实测）：2026-12-20 00:01:12 +08:00；goal `goal-a8d27b20-175b-448f-b547-adc45a9aadf4`。

## 1. 时间线与轮次

| 时间（本机） | 轮次 | 内容 | 状态/证据 |
|---|---|---|---|
| 00:01 | 启动 | 读取本机时间；建 goal；读计划；时钟/仓库 clean 核对 | goal active；`git rev-parse` `dbddfe8` |
| 00:02–00:20 | B-1 实现 | 读手册文本/PDF、hostmenu P2 数据/模型、render_menu、RealStatusSource 状态机/help/info、测试重写与 BFS 改造 | collect 646；focused 154；隐藏 Tk smoke 过 |
| 00:20–00:28 | B-1 核对 | m106 子代理对照 PDF 渲染页核对；纠正 A3/A4/D1/A1 层级；E-Dial 13 行、D1 LCD、HDR 组；值/默认/ASCII 边界；README/CLI 文案 | hostmenu+realscreen_menu 23 passed |
| 00:29–00:38 | B-1 gate | 初稿四文档+README+m108；提交 `a6b2e9e`；全量 gate | 646 passed/416.35s；四项 457.9s；AV149；exit 0 |
| 00:38–00:42 | B-1 辅助 | verify_evening/selfcheck/demo、无字体、隐藏 Tk smoke 日志、8+1 张正式图归档 | 全部 exit 0；no-font 166 passed,5 skipped；smoke 过 |
| 00:42–00:45 | B-1 初轮 clean-clone | HEAD `e16b0b9` 归档/解包；collect 646/selfcheck OK/focused 154/fast 33.4s/demo 11.9s；zip 10,145,114B；tracked 4043/initial 4045 | 全过（后被修复后最终 clone 取代） |
| 00:46–00:54 | B-1 复核与修复 | reviewer-v35-b：0 Blocker/2 Major/5 Minor/3 Nit；m109 侦察发现 P2 caption/help 超预算；修 legend P2、证据口径（直调 vs 可见 event_generate）、缩 caption/help、panel 改值 caption 后缀、60 行全 golden、`_menu_window`/提示、capture detail 拒绝、unused import、switch_tab 归零；+2 测试 | focused 156；menu 25；布局实测 MAX_REQ1293/REQ_W1017/caption997；visible event smoke 过 |
| 00:57–01:04 | B-1 最终 gate | 提交修复 `c639601`；全量 gate HEAD c639601 | **648 passed/385.76s**；四项 419.0s；AV149；exit0 |
| 01:05–01:25 | B-1 收尾 | reviewer addendum（0 Blocker/0 新 Major）；最终辅助/无字体；最终 clean-clone（HEAD c639601，zip 10,175,027B/tracked4045/initial4047） | verify/selfcheck/demo exit0；无字体 168 passed,5 skipped；clone collect648/selfcheck OK/focused156/fast32.9s/demo11.7s 全 exit0 |
| 01:25+ | B-1 收据提交 | 更新 m108/入口/收口/验收/推进并提交；进入 Phase C1 | 进行中 |
| 01:26–01:29 | B-1 收口 | 最终收据+review addendum 提交 `aab963a`；Phase B 完成 | 工作树 clean；B 全部 DoD 闭环 |
| 01:29–01:38 | C1 实现 | 新 viewport.py（工作区/DPI/fit/compact/clamp/scale 解析）；run_ui --ui-info/--sim-workarea（不建窗）；tests/test_ui_viewport.py 9 tests；实测本机 2560×1392/full、模拟1366×728/compact | collect 657；focused 20 files 165 passed；报告 m110 |
| 01:38–01:42 | C1 gate/clone | HEAD d8cf23c 全量 gate 657 passed/427.86s/四项466.5s/AV149/exit0；初轮辅助/无字体 177+5；初轮 clean-clone 全过 | 初轮收据（后被替换） |
| 01:42–01:48 | C1 reviewer 修复 | reviewer-v35-c1：0 Blocker/2 Major/6 Minor/5 Nit；修 M1 chrome 宽16（full 1066×1349/fit 992/768）、M2 惰性包初始化+运行时审计/无资产测试、m1 clamp 边界、m2 空sim=退出2、m3 文档、m4 严格校验、m5 隔离、m6 DPI 关系式、N1/N2/N4；test_ui_viewport 10 tests | collect 658/源def644/20 focused 166；提交后重跑 C1 最终 gate/clone/addendum |
| 01:48–01:55 | C1 最终 gate | 提交 b28ad24；全量 gate | **658 passed/438.28s**；四项476.0s；AV149；exit0 |
| 01:55–01:58 | C1 收尾 | reviewer addendum（M1/M2/m1–m6/N1/N2/N4 闭环，0 新 Blocker/Major，余 N6/N7 Nit）；辅助/无字体178 passed,5 skipped；clean-clone（zip 10,215,045B/tracked4049/initial4051；collect658 2.40s/selfcheck3.6s/focused166 12.7s/fast41.7s/demo15.0s 全exit0） | 全部通过；开始 C2 |
| 01:58–02:08 | C2 实现 | plan_responsive；panel_layout（pack_region 2D/legacy_valid）；TkApp 响应式（workarea fit/定位、compact Canvas+纵/横滚动、ui_scale Tk scaling、sim 标题/状态、8 控件父级改 _parent、面板 tile/级联、恢复位置 clamp）；run_ui --ui-scale/--sim-workarea；N6/N7 修 | test_ui_panel_layout 7 + test_ui_c2_responsive 5；collect 670/源def656/22 focused178；+session195 |
| 02:04–02:12 | C2 可见实测 | CUA 只读截图：full+3面板 bounds main(15,8,1036×1325)/float(1060,39,515×440)/controls(1578,39,587×658)/body(1060,700,790×312) 全在 work2560×1392、无叠；compact 125% bounds(165,8,1036×704)@sim1366×728，标题/状态标注；截图归档 docs/images/k3ii-v35-c2-*.png | 真实窗口实测；CUA 滚动 FOREGROUND_REQUIRED 未重试（隐藏 Tk 断言滚动） |
| 02:09–02:17 | C2 gate | 提交 95cbde6；全量 gate | **670 passed/435.67s**；四项474.1s；AV149；exit0 |
| 02:18–02:21 | C2 收尾 | 辅助/selfcheck/demo exit0；无字体190 passed,5 skipped（13.43s）；clean-clone（zip10,502,980B/tracked4056/initial4058；collect670 2.63s/selfcheck3.9s/focused178 17.7s/fast44.4s/demo15.4s 全exit0）；文档填数；reviewer-v35-c2 复核结果见下（初轮 4 Major 修复后闭环） |
| 02:21–02:23 | C3 真实输入尝试（失败记录） | 可见探针启动/布局日志；CUA 激活 FOREGROUND_DENIED；bg click（fresh screenshot 后）dispatched=true 但 Tk 无输入/无画面变化；未绕过、未重试；`m112_c3_input_probe.log` | 负结果：真实 OS 输入未验；不冒充 CUA 已验证；滚动/输入只读截图+内部事件路径为限 |
| 02:23–02:28 | C2 reviewer 修订 | reviewer-v35-c2：0 Blocker/4 Major/6 Minor/4 Nit；修 M1（anchor∩work+inside 校验；5 组外置 anchor；负 gap/重复 id）、M2（alpha=0 已映射 canvas 1017×655/content 1017×1276/1024×1449/1218×1739、xview .835→1、yview .513→1、菜单后 1293H）、M3（客户区 anchor→expand 外框；真实 bounds 重测）、M4（三处滚轮绑定 break+root guard+高精度步长+单测）、Minor（旧模式零影响条件化/cascade 文案/legacy 严格/CLI 无效参数运行时审计/Tk scaling close 恢复）；+3 tests → collect673/源def659/22 focused181/+session198 | 修订完成；02:27 复测真实 bounds：main(15,8,1036×1325)/float(1068,7,515×440)/controls(1586,7,587×658)/body(1068,668,790×312) | 
| 02:30–02:48 | C2 修订 gate | 提交 94b282e；reviewer-v35-c2 addendum（M1–M4 全闭环，0 Blocker/0 剩余 Major；840 组纯几何 BAD 0；5 条 Nit/Minor 不阻断）；全量 gate 重跑 | **673 passed/351.74s**；四项383.5s；AV149；exit0 @02:48:25 |
| 02:49–02:52 | C2 修订收尾 | 辅助/selfcheck/demo exit0；无字体193 passed,5 skipped（16.80s）；clean-clone（zip10,520,665B/tracked4058/initial4060；collect673 2.24s/selfcheck3.4s/focused181 18.4s/fast34.1s/demo11.8s 全exit0）；填收据 | C2 完成；准备 C4 |
| 02:52–02:54 | C4 工具/便携 | tools/ui_soak.py、tools/build_portable.py、tests/test_c4_tooling.py 4 tests；run_ui stdout/stderr None guard（pythonw --ui-info rc0/非法 scale rc2）；实测离线便携目录/zip（1,881 files；130,574,074B→zip 43,035,454B/SHA 4c0b417c…；verify_ok=true）；便携 info/selfcheck/compact125 截图 1034×672；zip 解包 info/selfcheck 过 | 4 C4 tests 过；collect677/源def663 |
| 02:55–03:04 | C4 soak 30/90/300s | 真实 run_ui --realscreen --auto 四窗；Win32 采样 5s；首轮 30s hash-only 误报 auto=0 保留并改 mtime+采样连续；复测 30s/90s/300s | **全 PASS**：6/18/60 采样、auto 6/6/18/18/60/60、4 窗稳定全在 work；WS 193.3→194.8/最高194.9MiB；Private 166.8→167.1/最高167.3MiB；CPUΔ1.55/6.41/20.17s；句柄491–494/GDI204–210 |
| 03:04–03:08 | C3/C4 文档+提交 | m112（C3 负结果）；m113（便携+soak）；入口/收口/验收/进度/README；提交 C4；后续 gate/clone/reviewer | 进行中 |
| 03:08–03:12 | C4 初轮 gate | 提交 266df44；全量 gate | 677 passed/364.82s；四项396.3s；AV149；exit0 @03:12:42 |
| 03:12–03:22 | C4 reviewer 修订 | reviewer-v35-c4：0 Blocker/3 Major/9 Minor/8 Nit；M1 detached pythonw 真 None sentinel（out_none/err_none true, rc0/rc2）；M2 summarize 空窗/中途死/metrics 缺失 fail + auto 阈值 N−1；M3 --replace/--zip 安全（仅本工具目录、拒危险路径/任意 zip、原子替换）；Minor -sE 隔离、验证自检产物清理、notices（unicorn 无 license 文本记录）、--check-only 缺资产、加固复算 30/90/300 全 PASS | +1 C4 test → collect678/源def664；便携重建最终 zip 43,038,909B/SHA e4f99069…f2885765/1,882 entries/含 manifest 目录 130,605,051B；解包+投毒 PYTHONPATH 隔离实测全过 |
| 03:23–03:30 | C4 复审 gate | 提交 70db64a；reviewer-v35-c4 addendum（M1–M3 闭环，0 Blocker/0 剩余 Major；余 6 Minor+2 Nit 非阻断）；全量 gate | **678 passed/361.92s**；四项393.5s；AV149；exit0 @03:29:55 |
| 03:30–03:33 | C4 复审收尾 | 辅助/selfcheck/demo exit0；无字体198 passed,5 skipped（17.24s）；clean-clone（zip10,640,722B/tracked4077/initial4079；collect678 2.17s/selfcheck3.0s/focused186 18.2s/fast30.8s/demo10.8s全exit0）；填收据 | C4 完成；进入 Phase A/D |
| 03:34–03:38 | Phase A 时间盒 | 写 E1/E2/E3 只读脚本并执行：E1 handle=r1/mask=r5 校正；E2 2M 诊断；E3 GuestCall.post_event 三工作位+20M；资产 sha 前后不变；归档 `_analysis/phase_a/` + m114 | **E1 负**（P-cold 3,539,094 idle-wfi/2 非 tick；P-resume +20M/200tick=100 tick+5 非 tick handle60/121/126；target=0）；**E2 负**（2M/20块/SVC1445/里程碑一致；服务/事件/显示/按键全0）；**E3 负**（POST True/[4,1,1]/state[1,1,1]；仅 DPU 7,088@0x500+DISP 7,088；commit/layer_upload/UI14/draw/present/descriptor=0；handle FFFFFFFF；对照全0）；m107 全负分支→Phase A 只读不可解锁，止损 |
| 03:38–03:40 | Phase A 收尾 | 更新入口/收口/验收/README/进度；m114；提交 5ed8bf9（12 files +612/−2） | Phase A 全负归档/止损完成 |
| 03:40–03:52 | Phase D 工程化 | 版本 35.0.0；CHANGELOG；doc_guard/collect_receipts/ci_local/release_check 工具；发布前清单/文档索引；tests/test_d_engineering.py 6 tests；m115；入口/收口/验收/README/进度 Phase D 节；首轮提交 b11ca43；全量 gate | **684 passed/370.21s**；四项401.6s；AV149；exit0 @03:52:44；doc_guard 9文件0命中；docs CI 2.55s；fast CI PASS 21.91s；release_check 预览 ok |
| 03:52–03:58 | Phase D reviewer 修订 | reviewer-v35-d：1 Blocker/2 Major/6 Minor/2 Nit；B1 清除误入 c2probe_ok734gl1/frame.png、删 debug.log/pytest-cache、.gitignore 加 c2probe_*/debug.log、amend 清理；M1 m115/四文档/README/清单收据写实、doc_guard 扩至 m114/m115+回填/填入语境；M2 collect_receipts failed/errors/多摘要/缺失日志/真实 clone 形状，不伪造计数；Minor allow-dirty warn、collect 无 cache、zip entries/testzip、ci full 加 verify_evening/demo、索引历史链接/清单数字/扫描数 | doc_guard 11文件0命中；D tests 6 pass；release_check preview ok/warnings=[git_clean(allow-dirty)]；clean 提交后 strict |
| 03:58–04:03 | Phase D 复核重验 | amend af3240e（清 c2probe/debug.log）；全量 gate | **684 passed/371.15s**；四项402.5s；AV149；exit0 @04:02:56；初轮 b11ca43 684/370.21s 日志另存 |
| 04:03–04:11 | Phase D addendum 续修 | reviewer-d Addendum-1：B1 闭环、M2 代码/测试闭环、M1 余 m115 占位与守卫盲点；提交 1a2db2d（doc_guard 收据标记/未完成语境模式+坏文件测试+docstring；m115 实填 af3240e 收据；文档同步）；全量 gate | **684 passed/370.46s**；四项401.9s；AV149；exit0 @04:11:23；**Addendum-2：0 Blocker/0 剩余 Major；B1/M1/M2 闭环**（余1非阻断 Minor：收尾措辞/守卫盲点，本轮改为完成态实据） |
| 04:12–04:15 | Phase D 最终收尾 | 辅助/selfcheck/demo exit0；无字体204 passed,5 skipped（23.13s）；clean-clone（zip10,720,049B/tracked4095/initial4097；collect684 2.09s/selfcheck2.9s/focused192 23.1s/fast31.1s/demo11.2s 全exit0）；收尾 docs 提交 a93cd68 | 全过；release_check strict（clean HEAD a93cd68，portable zip）READY blockers[] warnings[]；doc_guard 11文件0命中；ci docs PASS |
| 04:16–04:33 | Post-D 长稳/加固 | 900s 四窗 auto soak（180采样/auto180/180/4窗稳定；WS193.08→195.14 max195.26；Private max167.43；CPUΔ60.61s；句柄488–494/GDI204–210；exit0）；ui_soak 加 DWM visible_bounds/sim workarea/原型返回值/exit必须0/--replace；build_portable 预检先于删旧out、PID tmp、README许可、prefix license；doc_guard 未来时模式；tools/real_input_probe.py | 900s PASS；compact125 首轮 raw GetWindowRect 底733>728 fail→CUA+DWM 可见界实测全在1366×728→加可见界判据重跑 PASS（24采样/auto24/24；raw=false如实记录）；便携重建 43,053,315B/SHA491efc72…/1,887 entries；解包+投毒PYTHONPATH全过 |
| 04:33–04:50 | Post-D 收尾/初审 | m117；README/CHANGELOG/清单/入口§10/收口§12/验收/索引/进度更新新 hash/size；提交 2a3759b；全量 gate；reviewer-e 初轮 | gate **684 passed/359.19s/四项389.4s/AV149/exit0@04:47:13**；reviewer-e：0B/2M/4m/3N（M1 历史/当前 artifact 混写；M2 doc_guard 未扫 m117） |
| 04:50–04:57 | Post-D reviewer-e 修复 | 7f5f9a2：C4 历史与 post-D 当前值分离；doc_guard 扩 12 文件含 m117+未来时/本轮模式+正向/已完成测试；m117 实填、首轮 raw-only 披露、不外推；visible_bounds/raw 合成测试；m113/m115/索引/CHANGELOG 清理；全量 gate | **684 passed/358.26s/四项388.5s/AV149/exit0@04:56:35**（日志另存 m118_gate_v35_e_7f5f9a2.txt）；Addendum-1：M2 闭环，M1 余 3 文件旧值 1,882/130,636,958B 与 8543b |
| 04:57–05:02 | Post-D 最终收尾 | 9f40621（仅 docs/注记）：3 处改 1,882/130,605,051B/e4f99069…f2885765；README Phase D 历史 11 文件恢复；入口 C4 历史仅 m113；900s 旧 schema 注明；m117 列残项；m118 addendum 入库；aux/无字体；clean-clone；reviewer-e Addendum-2 | **Addendum-2（9f40621）：0 Blocker/0 剩余 Major；M1/M2 闭环**；aux verify/selfcheck/demo exit0、无字体 **204 passed,5 skipped/21.63s**；clean-clone zip10,768,969B/tracked4104/initial4106/collect684(1.81s)/selfcheck3.0s/focused192(22.1s)/fast30.3s(verify_all19.2/lv10.4/consistency0.6；四项30.2s)/demo10.7s 全exit0；收尾 docs 提交后 doc_guard 12文件0命中/ci docs/release_check strict 实跑（见入口§10） |
| 05:01–05:10 | Post-RC full CI | clean HEAD 1185d08 实跑 `tools/ci_local.py --layer full` | **PASS 516.3s exit0**：9步 rc0（pytest_full356.32/verify_evening112.65/selfcheck2.87/demo_fast10.53 等）；ignored 日志 refs/ci_full_e_logs |
| 05:10–05:40 | Post-RC 1800s soak | 四窗 origin `--auto` 1800s | **PASS**：360采样/auto360/360；raw bounds稳定/在work；WS193.05→194.95/最高195.16MiB；Private最高167.76MiB；CPUΔ109.8s；句柄487–493/GDI204–209；exit0；`ui_soak_1800.*` |
| 05:40–05:50 | Post-RC forest600 soak | 四窗 forest 主题 `--auto` 600s | **PASS**：120采样/auto120/120；WS193.45→194.96/最高195.51MiB；Private最高168.17MiB；CPUΔ35.21s；exit0；`ui_soak_forest600.*` |
| 05:50–06:00 | Post-RC 可选 E4-lite + 报告 | 服务表只读读写 watch（P-cold/P-resume 10M）；m119/m120；入口§11/收口§13/验收/README/CHANGELOG/索引/进度更新；m114 注记 | E4-lite：P-cold 读4,355/写1,256（仅4真登记槽0-based7/8/16/39，空槽0读）；P-resume 10M读0写0；静态字面量0；资产不变；不改 Phase A 结论；测试684；不发布 |
| 06:51–07:00 | Post-RC 3600s soak + C3 重试 | 1小时四窗 origin auto soak（m121）；随后一次 C3 可见探针重试（激活/模拟点击/系统输入审批） | **3600s PASS**：720采样/auto720/720；WS197.00→197.87/最高198.48MiB；Private最高168.77MiB；CPUΔ217.73s；GDI204–210；句柄639→540平台；raw/visible bounds稳定；exit0；`ui_soak_3600.*`。**C3仍未验**：Win32 实测探针到前台；模拟点击无INPUT；`useSystemInput:true`等待审批30s超时未执行；未重试/未绕过/未自写SendInput；watchdog关闭无残留；`m121_c3_retry.log` |
| 07:00–07:10 | Post-RC 最终收尾 | m121/m119/m112 注记；入口§11/收口§13/验收/README/CHANGELOG/索引/进度更新；3600s 产物入库；收尾提交+doc_guard/ci docs/release_check strict | 测试684/源def670；不外推/未发布/未签名；最终 clean HEAD 复核结果见入口§11 |
| 07:25–08:26 | Post-RC forest3600 一小时 soak | forest 主题四窗 `--auto` 3600s（m123） | **PASS**：720采样/auto720/720；raw+可见 bounds稳定全在work；WS192.86→194.61/最高194.77MiB；Private最高167.26MiB；CPUΔ214.44s；GDI204–210；句柄487–499平台（非持续增长）；exit0；`ui_soak_forest3600.*` |
| 06:54–07:25 | Post-RC compact125 1800s soak | sim1366×728/scale1.25/四窗 `--auto` 30min（m122） | **PASS**：360采样/auto360/360；可见外框稳定全在sim（main[165,8,1036×704]/float[9,2,623×470]/body[33,26,948×320]/controls[57,25,718×701]）；raw=false如实保留；WS193.17→194.96/最高195.00MiB；Private最高167.32MiB；CPUΔ107.86s；句柄487–493；GDI206–209；exit0；`ui_soak_compact125_1800.*` |

## 2. 关键决策与发现

- **PDF 渲染页 > 文本层**：m106 发现 `k-3-2.txt` 的字形错映射（P→G、U1/U2/U3→O/P/Q、Tv/Av/P LINE→I/J/GLINE）与层级列错位；以 PyMuPDF 渲染页核对 A1/A3/A4/D1 等结构，得到 91 顶层/60 组内行。最终数据/门禁以渲染页为准。
- **Custom Setting 页签命名异常**：文本层/既有项目口径 E1–E4；PDF 渲染字形及个别正文似 C1–C4。保留 E1–E4（避免与 Movie C1 冲突），诚实记录异常。
- **BFS 避免乘积爆炸**：P2 菜单内部状态 ~14 页签×行；若从每个可达来源态展开 MENU 内部状态，8s 已 19.6 万状态。改为非菜单态全量 BFS + 13 来源等价类逐一 MENU 进入/退出验证，保留 caption 一致性回归且测试快速通过。
- **P2 导航语义**：根页 4WL/4WR 跨 14 页签循环（宿主替代真机 Q/R）；子菜单 4WL/4WR 改 HostParams；只读 detail 4WL/4WR/4WOK 只提示；Playback 内 MENU 从 B1 起并恢复原 page/caption/内部状态。
- **计划排序**：先 B（高确定性、用户可直接感知菜单）→ C（响应式/真实输入/打包/长稳）→ A（高风险时间盒，m107 侦察已并行完成）→ D/Docs 收口。
- **C1 分步**：先做不改变现有窗口/像素的纯逻辑/只读诊断（viewport.py + --ui-info + 10 tests），避免在未掌握真实面板尺寸时直接改布局；实测切页签/子菜单/只读页布局预算与 100% 基线；C2 再接入 fit/compact/面板 work-area 安全策略/--ui-scale。
- **C1 复核教训**：① 声明了 chrome 宽 16 就必须在 full/fit 全用上，不能只取高度；② 包 __init__ 的 eager import 会让「纯离线诊断」偷偷带上 unicorn/Tk 链，PEP 562 惰性导出后由运行时 `sys.modules`/audit hook 真正证明；③ clamp 的中间带（能放入工作区但放不下双留白）必须收缩留白，不能一刀切贴 margin；④ 空串参数 `--sim-workarea=` 要用 `is not None` 判，否则静默落入正常启动。
- **C2 布局发现（真实测量）**：2560×1392 工作区三面板一列高 1416–1426 > 1384 可用；旧 fallback 会把面板塞到主窗/任务栏。改 `pack_region` 2D 打包：float(515×440)+controls(587×658) 同行 1105×658，body(790×312) 在下 → 1105×973，放右侧；真实 CUA 验证主窗移到 (15,8)（外框至 1333≤1392），三面板成两行 tile_right 于 (1060/1578,39..700)，无叠不压主窗。极小屏四窗面积不足才 cascade，并在状态栏说明降级，不声称无叠。
- **C2 滚动/缩放**：compact 用 Canvas+纵/横滚动条，8 类主控件父级改 `_parent`；隐藏 Tk 实测 full `1034x1293+8+8`、sim1366 `1034x672+158+8`（region 1276H、底可达、菜单打开后仍覆盖）、sim1024 `992x712+8+8`、125%/150% scaling≈1.6663/1.998、contentH1449/1739；只有缩放的 compact 仍左对齐 (8,8) 给面板留空间，工作区过小才居中。
- **C2 诚实边界**：CUA 滚动因 FOREGROUND_REQUIRED 未激活/未重试，不声称真实滚轮；滚动可达性由隐藏 Tk 自动断言（scrollregion/yview/params_bottom）与可见窗口滚动条存在证明；`--sim-workarea`/`--ui-scale` 在标题/状态显式标注；真实 125/150% DPI 显示器未测；未改固件/镜像/检查点/引擎/旧屏像素。
- **C2 复核修订教训**：① 面板排布必须对 anchor 与工作区求交并在返回前逐窗验证在界（reviewer 720 组探针 283 组越界全部来自屏外 anchor）；② withdraw 根窗的 Canvas 是 1×1，yview_moveto(1) 必到底——测试必须用 alpha=0 已映射窗口断言真实 canvas/xview/yview；③ Tk `winfo_rootx/rooty/width/height` 是客户区，不是含标题栏外框，面板避让要扩外框；④ root `<MouseWheel>` 会抢拨轮/参数值的滚轮改值，控件绑定必须 `"break"`+root 按 widget 跳过。
- **C3 真实输入负结果**：CUA 窗口级截图/布局日志可用；需要前台的 activate 被 Windows 拒绝（FOREGROUND_DENIED），background click dispatched 但 Tk 未收到有效输入；按规则未绕过（不脚本伪造系统输入）、未重试。故真实 SendInput/UIA 路径本机本会话未验证，仅记录探针日志/负结果；C2 的滚动/菜单可达仍由映射 Tk 自动断言与可见截图支撑，不冒充真实点击/滚轮已验。
- **C4 便携决策**：PyInstaller 未安装且不联网安装；实际构建离线完整 CPython3.13.12+Tk（非 embeddable）+unicorn 2.1.4+Pillow 12.1.1 目录与 zip；不打包 Windows 字体（许可）/docs/tests/refs/其余 site-packages；必需 p0_image.bin、可选 boot.k3s；zip 仅本机 ignored 产物不发布（43,035,454B≈41.04MiB；解包压缩包实测 info/selfcheck 通过）；manifest 记录许可证元数据（unicorn BSD、Pillow MIT-CMU，非法律意见）。
- **C4 soak 度量教训**：`--auto` 每 1.5s 重写示意屏 PNG 但示意屏内容不含 tick，**图片字节/hash 不变**；只比 hash 会把持续自动帧误判 0。改按 mtime/hash 变化且每个 5s 采样点连续命中统计 `auto_update_samples`；保留首轮失败记录，再用 30/90/300s 三档复测全 PASS（60/60 连续），内存平台期 193→194.8MiB、句柄/GDI 稳定。
- **C4 诚实边界**：soak 不做菜单真实点击（C3 前台拒绝，不伪造输入）；只在 96DPI 单屏 origin 四窗 auto 做 30/90/300s，不外推小时级无泄漏；便携未在无 Python 干净机/非 Windows/未双击 bat 交互/未签名未发布；`pythonw` 只验 `--ui-info` 路径。

## 3. Phase A 并行侦察（只读子代理，00:04–00:20）

- 产出 `_analysis/m107_phase_a_scout.md`：确认 14 站点 0 命中闭环、表 A 39 等待者仅 8 匹配/31 零匹配、服务槽 120 中 4 真登记/116 桩、显示三兄弟零投递、display driver handle -1、C-Core 诊断 2M 非真机语义等；给出 E1–E4 最小可证伪实验与回退建议。仅为只读报告，未运行任何新模拟器实验，不声称解锁。

## 3b. Phase C 并行侦察（只读子代理，00:30–00:46）

- 产出 `_analysis/m109_phase_c_recon.md`：实测 Tk DPI awareness=0、work area 2560×1392（任务栏 48px）而 arrange_panels 用 1440；小屏 1366×768/1280×720 三面板 fallback 压主窗/越界；要求无 DPI/minmax/滚动。**发现 v35 P2 初版 menu root req 1240×1310 > 主窗 1034×1293、caption 1220 会横切** → 已触发本轮修（见上表）；提出 C1 viewport 纯逻辑/workarea/--ui-scale/--ui-info → C2 scroll host/小屏策略 → C3 SendInput 真实输入 smoke → C4 便携目录评估+30/90/300s soak；PyInstaller 未安装，首选离线完整 CPython+Tk 目录 zip（非 embeddable），运行期依赖 unicorn+Pillow，p0_image.bin 必需，boot.k3s 可选。仅评估，未安装/未发布/未运行长稳。

## 4. 待办（滚动）

- [x] B-1：reviewer 修复后最终 gate（648 passed/385.76s）/ 辅助 / clean-clone / reviewer addendum（0 Blocker/0 新 Major）；收据提交后完成。
- [x] C：响应式/DPI（C1/C2 完成，C2 reviewer 复核通过）；真实输入 smoke（C3 负结果：前台拒绝，未绕过，待用户前台）；便携打包评估（C4 实际构建离线目录/zip）；长稳/性能（C4 30/90/300s PASS）；C4 gate/复核收尾中。
- [x] A：E1/E2/E3 只读时间盒全负（m114；`_analysis/phase_a/` 3 脚本+3 输出；资产不变）；m107 全负分支→零补丁只读不可解锁、止损；E4 可选静态映射未做；不改产品/基线。
- [ ] D：工程化（文档抽数/CI/发布准备，不发布）。
- [ ] 09:30 到点收尾汇总。
