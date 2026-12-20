# PENTAX K-3 II 固件模拟器 · 最终验收 v35.0（2026-12-20 长程目标）

> 逐阶段追加；当前为 Phase B（Menu P2）验收记录。全流程不发布；发布需用户另行明确授权。

## Phase B（Menu P2）验收

| 验收项 | 判据 | 当前结果 |
|---|---|---|
| 5 类 14 页签目录 | A1–A4/B1/C1/D1–D4/E1–E4、B2/C2 不存在 | PASS（模型/测试/信息字段） |
| 手册数据核对 | 91 顶层/60 组内行，对照 PDF 渲染页 | PASS（m106 + 数据测试；Category 合计 Rec 26/51、Playback 6/4、Movie 7/0、Set-up 25/5、Custom 27/0） |
| 根页切页签 | 4WL/4WR 跨 14 页签循环、重置首行/清提示；子菜单不切页签 | PASS（模型+realscreen+本地 hidden/visible Tk smoke） |
| 可调子菜单 | 仅 Image Capture Settings 4 项；前 3 接 HostParams；RAW 仅 PEF 提示；确认/取消 | PASS |
| 只读子页 | 13 个 detail 组；4WU/4WD 选；4WL/4WR/4WOK 不改值；MENU 回 root；60 子项全 golden | PASS（含 13 行 E-Dial 窗口/`rows 7-13/13` 断言） |
| Playback 内 MENU | B1 起；退出恢复 page/caption/movie/浮层状态 | PASS（定向测试+13 来源等价类 BFS） |
| 旧行为/像素 | 旧四屏/Playback 像素不变；键条 13 键；主窗 main_size 不变 | PASS（旧测试保持；BFS；旧 PNG 断言） |
| 布局预算 | menu root req ≤ 1034×1293；caption/help 不横切/不压 params | PASS（修后实测 MAX_REQ 1293 / MAX_REQ_W 1017 / captionW 997 / helpH 329，`m108_layout_budget.txt`） |
| 测试 | collect 648（634+14）；19 UI focused 156 passed；无字体 168 passed, 5 skipped in 8.14s | PASS |
| 全量 gate | 初轮 646 passed/416.35s；最终 HEAD `c639601`：648 passed / 0 skipped / 1 warning in 385.76s；四项 419.0s；AV 149；exit 0（`m108_gate_final.txt`） | PASS |
| 辅助验证 | 最终 verify_evening / selfcheck exit 0（全部通过）、demo --fast exit 0；本地 hidden 直调+可见 event_generate smoke 过（ignored，非 OS 输入） | PASS |
| 文档/门禁 | README+入口+收口+推进+验收；doc audit/consistency；clean-clone | 最终 consistency 全部一致（入口648/README648/源def634/collect648）/doc audit 0 未解释；最终 clean-clone HEAD c639601：648 collected / selfcheck OK / focused 156 / fast 32.9s / demo 11.7s / zip 10,175,027 B；全部 PASS |
| 独立复核 | reviewer-v35-b 无 Blocker；2 Major+Minor 修复；addendum 复核 | 初轮 0 Blocker/2 Major/5 Minor/3 Nit；addendum 0 Blocker/0 新 Major；Major M1/M2 闭环；Minor M1–M4 修、M5 文档化；Nit N1–N3 处理；N4 时点 Nit 由最终 gate 闭环 |

边界：宿主演示菜单，非固件像素/非真机菜单树/非实时设置；图标型/长句默认/命名异常已披露；不改固件/镜像/检查点/引擎；未发布。

## Phase C1（宿主视口纯逻辑 + 工作区/DPI 诊断基础；reviewer 闭环）

| 验收项 | 判据 | 当前结果 |
|---|---|---|
| 纯逻辑模块 | viewport.py 仅 stdlib ctypes/math/os/sys；无 Tk/PIL/unicorn/固件导入；schema ui-viewport-v1；k3ii.ui 惰性导出 | PASS（AST + 运行时 sys.modules/audit hook） |
| 工作区/DPI 诊断 | 本机只读实测 work_area 2560×1392、dpi 1.0、full、fit 1034×1293；不改任何状态 | PASS（`run_ui --ui-info`） |
| 分类/fit/clamp/scale（reviewer 修复后） | full 边界 **1066×1349**（含窗框宽 16）；多工作区 fit 不越界（1024→992×712 等）；clamp 能放入但无留白时不越界、仅超大时贴左/上并保留溢出；auto/显式 scale/round/非法验证 | PASS（10 tests） |
| CLI/导入链（reviewer 修复后） | `--ui-info` 不建窗、不依赖镜像/检查点（复制 run_ui 到无资产临时目录仍 rc0）；运行时无 tkinter/PIL/unicorn/session/input/TkApp 导入、不读镜像/检查点/帧；空/非法/孤立 `--sim-workarea` 退出 2；`--help` 列出；旧 EmulatorSession 导入可用 | PASS（子进程黄金 + 隔离/审计） |
| 测试计数 | collect 658（648+10）；源 def 644；20 focused 166 passed | PASS |
| 全量 gate / clean-clone / 复核 | C1 修订后实跑；文档/门禁一致 | 修订后 `b28ad24` gate **658 passed/438.28s/四项476.0s/AV149/exit0**；辅助/无字体 178 passed,5 skipped；clean-clone collect658/selfcheck3.6s/focused166/fast41.7s/demo15.0s 全 exit0；reviewer addendum 0 新 Blocker/Major，M1/M2+小项闭环；余 N6/N7 Nit 在 C2 修 |
| 诚实边界 | C1 未接入真实窗口布局；C1 无 `--ui-scale` CLI（仅 API/诊断字段，C2 新增并应用）；模拟不等价真实 DPI 屏 | 已写明 |

## Phase C2（响应式主窗 + 安全面板排布 + `--ui-scale`；reviewer-v35-c2 复核通过）

| 验收项 | 判据 | 当前结果 |
|---|---|---|
| 工作区 fit/compact 计划 | chrome 16×40 计入；2560×1392→full 1034×1293@8,8；1366×728→compact 1034×672@158,8；1024×768→992×712@8,8；显式缩放触发 compact | PASS（纯+映射 Tk） |
| 滚动可达（M2 修复） | alpha=0 已映射根窗：canvas 实际 1017×655；content 1017×1276/1024×1449/1218×1739；yview 初始<1→到底1；150% xview .835→1；菜单打开后 content/region 1017×1293、yview 到底；full+1.25 xview .9845→1 | PASS（映射 hidden Tk 实测值） |
| `--ui-scale` | auto/0.75–2.0 校验；空串/非法 exit2；Tk scaling=96/72×scale；125%→1.6663/150%→1.998；非auto非realscreen exit2；`--ui-info` 返回 effective；close 恢复 scaling | PASS（映射 Tk+CLI+运行时审计+代码/静态） |
| `--sim-workarea` | 仅 `--ui-info`/`--realscreen`；realscreen 真实窗口适配模拟值；标题/状态/JSON 明示模拟 | PASS（真实 compact 窗口 bounds 1036×704@1366×728；标题/状态） |
| 安全面板排布（M1/M3 修复） | 客户区 anchor(16,39,1034,1293)→扩外框(8,7,1050,1333)；真实 bounds main(15,8,1036×1325)/float(1068,7,515×440)/controls(1586,7,587×658)/body(1068,668,790×312) 全在 work2560×1392 内无叠、不压外框；anchor 外置 5 组纯几何全在界不越出；负 gap/重复 id 拒绝；legacy 严格整数/正尺寸/anchor 在界 | PASS（真实 CUA bounds + 纯/fake 测试） |
| 滚轮语义（M4 修复） | 拨轮画布/值标签/参数值滚轮不触发页面滚动（单测 0 次），控件绑定返回 break，root 对特殊 widget 跳过；高精度 |delta|<120 仍 ±1 格 | PASS（单测+静态绑定断言） |
| 位置 clamp/旧模式零影响 | 仅响应式恢复保存位置 clamp（(-500,999)→(4,284) 等）；非响应式 (-500,999) 原样；旧 2560×1440 fake→legacy；arrange_panels 非响应式走旧屏幕/anchor | PASS |
| 旧行为/像素 | 未改示意屏像素/键条；full 100% 主窗内容完整，仅位置改为工作区外框 (8,8) 与面板 2D 打包；旧聚焦测试保持 | PASS（全量套件 + CUA 截图） |
| 测试计数 | collect 673（658+15）；源 def 659；22 focused 181 passed；+session 198 passed | PASS |
| 全量 gate/clean-clone/复核 | 修订后重新实跑；文档/门禁一致 | **PASS**：修订后 `94b282e` gate **673 passed/351.74s/四项383.5s/AV149/exit0**；辅助/无字体 **193 passed,5 skipped/16.80s**；clean-clone collect673(2.24s)/selfcheck3.4s/focused181(18.4s)/fast34.1s/demo11.8s 全 exit0；reviewer addendum **M1–M4 全部闭环，0 Blocker/0 剩余 Major**（余 5 Nit/Minor 不阻断）；初轮 670/435.67s 为历史 |
| 诚实边界 | 真实 125/150% DPI 屏未测；CUA 滚动/点击因 FOREGROUND_REQUIRED/DENIED 未成功未绕过；极小屏 tile_work 可覆盖主窗/cascade 可贴边溢出；C2 时点未做 C3 真实输入/C4（见下节） | 已写明 |

## Phase C3 / C4（真实输入负结果 + 便携评估 + UI soak；reviewer 复核通过）

| 验收项 | 判据 | 当前结果 |
|---|---|---|
| C3 真实系统输入 | 可见窗口 CUA 点击 MENU/4WD/4WOK 驱动真实 Tk 输入；或如实记负 | **未验证（负结果）**：后台 click dispatched=true 无输入效果；activate `FOREGROUND_DENIED`；未绕过/未用脚本伪造；报告 m112/日志入库；不冒充通过 |
| C4 便携构建（reviewer 后） | 离线完整 CPython+Tk+unicorn/Pillow 目录+zip；必需/可选资产；不含字体/许可说明；PyInstaller 未安装事实；安全 replace/zip | **PASS（本机实测）**：plan 1,878/130,578,184B；manifest 前 1,881 文件/130,580,267B、含 manifest 1,882/130,605,051B；zip **43,038,909B（≈41.05MiB）SHA-256 e4f99069…f2885765、1,882 entries**、无自检/运行产物；verify_ok=true（3 条 `-sE -B` 命令）；p0_image 必需、boot.k3s 可选已带；fonts false/PyInstaller false；unicorn wheel 无 license 文本已记录；`--replace/--zip` 安全护栏测试过 |
| C4 便携运行 | 便携解释器独立导入/`--ui-info`/`--selfcheck`/compact125 UI；zip 解包独立 + `-sE` 隔离 | **PASS**：unicorn2.1.4/Pillow12.1.1/tkinter rc0；ui-info（sim1366+1.25→compact1034×672/eff1.25）rc0；selfcheck 全过；compact 125% 1034×672 PNG 归档（最终重建后）；zip 解包到新目录 + 投毒 `PYTHONPATH=C:\nonexistent_poison_path`，`-sE -B` info/selfcheck/screenshot 全 rc0；未在无 Python 机/未双击 bat/未非Windows，已声明 |
| C4 UI soak（reviewer 后） | 真实 run_ui `--auto` 四窗；bounds 稳态/在 work；auto 连续；内存/CPU/句柄/GDI 趋势；30/90/300s；空窗/中途死/metrics 缺失必 fail | **PASS**：30s/90s/300s（6/18/60 采样；auto 6/6、18/18、60/60；window_counts 全 4、stable/in-work；WS 193.24→194.22/193.54→194.82/193.09→194.82 max194.86；Private max 167.29/167.62/167.27；CPUΔ1.55/6.41/20.17s；句柄494max；GDI210max）；加固 summarize 后原样本复算全 PASS；auto 按 mtime 统计（首轮 hash-only 误报已修保留历史）；不伪造交互、不外推小时级 |
| C4 工程化/测试（reviewer 后） | tools/ui_soak.py、tools/build_portable.py、run_ui pythonw None guard、tests/test_c4_tooling.py 5；真 None/安全/空窗 fail | **PASS**：5 tests 过（soak self-test/dry-run、summarize 空窗/中途死/metrics/阈值、便携计划/资产/排除、DETACHED pythonw 真 None sentinel rc0/rc2、replace/zip 安全/缺镜像）；collect 678/源 def 664/22 focused 181/+session 198 |
| C4 收据与复核 | 修订后全量 gate/辅助/无字体/clean-clone/reviewer | **PASS**：修订后 `70db64a` gate **678 passed/361.92s/四项393.5s/AV149/exit0**；辅助 exit0；无字体 **198 passed,5 skipped/17.24s**；clean-clone collect678(2.17s)/selfcheck3.0s/focused186(18.2s)/fast30.8s/demo10.8s 全 exit0；reviewer addendum **M1–M3 全部闭环，0 Blocker/0 剩余 Major**（余 6 Minor+2 Nit 不阻断）；初轮 266df44 677/364.82s 为历史 |
| 诚实边界 | C3 未验不冒充；C4 不发布/不上传/未签名；无字体许可/无 PyInstaller 事实；soak 只测 30/90/300s 本机 | 已写明（m112/m113/入口/收口） |

## Phase A 只读时间盒（E1/E2/E3 全负；未解锁）

| 验收项 | 判据 | 当前结果 |
|---|---|---|
| E1 投递归因 | P-cold/P-resume 各 20M 预算；handle=r1/mask=r5；target105/106/107=0；非 tick 上下文/ring | **负**：P-cold 3,539,094 idle-wfi，2 非 tick handle20/22 mask0x80000000；P-resume +20M/200tick=105 次（100 tick handle128/mask0x02 + 5 非 tick handle60/121/126）；全 SVC/LR0x215203C；target0、位图0、commit0；block ring 24（非逐指令32，已声明） |
| E2 C-Core 诊断 2M | 诊断跳过 SCTLR；里程碑/SVC 可复现；服务/事件/显示/按键副作用全 0 | **负**：2,000,000/20块/count/wall1.91s；SVC{2:1445}；里程碑23/16485/418334/418335/418336/418337；全部 PC/内存写0；位图0/0/0；[0x4041E87C]=0；复跑一致 |
| E3 强制三工作位 +20M | POST_VERIFY 成功；看 commit/layer_upload/UI14/draw/present/handle；对照无注入 | **负**：POST True/位图[4,1,1]/state[1,1,1]；+20M/200tick 仅 DPU 7,088 次 offset0x500 + DISPLAY_STATE 7,088；commit0/layer_upload0/UI14=0/draw0/present0/descriptor0/handle0xFFFFFFFF；对照10M全0 |
| 约束与资产 | 只读镜像/检查点；不改引擎/固件/产品/测试；运行前后 sha256/mtime | **PASS**：p0_image `1b87bf35…14cfc`、boot.k3s `9bbf202b…dd42` 前后不变；`ASSET_UNCHANGED=True`；仅新增 `_analysis/phase_a/`（3脚本+3 UTF-8 输出）与 m114；未启动 Tk/gate |
| Phase A 决策 | 按 m107 §4.2 全负分支止损；不声称解锁/自然调度/真机 | **成立**：零补丁只读约束下不可解锁；停止 A 线新假说；E4 可选静态映射未做；产品 UI 仍宿主演示，不修改基线/标注；报告 `_analysis/m114_phase_a_results.md` |

## Phase D 工程化 / 发布准备（不发布；release-candidate 证据）

| 验收项 | 判据 | 当前结果 |
|---|---|---|
| 版本/变更日志 | VERSION=k3ii.__version__=CHANGELOG=35.0.0；CHANGELOG 含 A/B/C1/C2/C3/C4/D 摘要与未发布边界 | PASS（release_check version 一致性；tests） |
| 占位符/自动抽数 | doc_guard 扫描有效文档无占位/回填残留，坏文件必命中；collect_receipts 从 gate/clone 日志抽取关键数字 | PASS（6 tests；真实 m113 gate 抽取 678/0/1/361.92、四项393.5、AV149、wrapper exit0；真实 clone 双 -q 无摘要不伪造 pytest，仅抽到 HEAD/collect/5 步耗时） |
| 本地分层 CI | docs 层实跑通过；fast/full 列表与 dry-run 正确；缺 p0_image 明确退出3；无网络/不上传 | PASS（ci_local docs 实跑；清单测试；工具 AST 离线） |
| 发布前检查/清单/索引 | release_check 版本/文档/collect/资产 sha/doc_guard/跟踪安全/可选 zip；发布前清单 NO-GO/未勾选；文档索引+历史索引 | PASS（release_check schema/资产/计数/伪造 zip fail 测试；清单/索引入库；最终严格校验见入口 §9） |
| 测试计数 | collect 684（678+6）；源 def 670；22 focused 181；D 6 | PASS |
| 门禁/clean-clone/复核 | Phase D 提交后全量 gate、辅助/无字体、clean-clone、reviewer-v35-d | **PASS**：最终 HEAD `1a2db2d` gate **684 passed / 370.46s / 四项401.9s / AV149 / exit0**；辅助 exit0；无字体 **204 passed,5 skipped / 23.13s**；clean-clone collect684(2.09s)/selfcheck2.9s/focused192(23.1s)/fast31.1s/demo11.2s；**reviewer-d Addendum-2：0 Blocker/0 剩余 Major；B1/M1/M2 闭环**；收尾 doc_guard/ci docs/release_check strict 通过；不发布 |
| 发布边界 | 未发布/未上传/未签名/无 tag/无 remote；C3 未验、C4 干净机/非Windows/双击 bat 未验、真实DPI 未测、unicorn license 文本缺口 | 已写明（发布前清单 NO-GO for public release） |

## Post-D 加固与长稳复验（m117；不发布）

| 验收项 | 判据 | 当前结果 |
|---|---|---|
| 900s 四窗 auto soak | 180 采样；4 窗稳定/in-work；auto 连续；资源趋势；exit0（产物为加固前旧 schema，无 visible_bounds/raw 诊断字段；加固后 summarize 内存复算 PASS，未改写 JSON） | **PASS**：auto 180/180；WS 193.08→195.14/最高195.26MiB；Private max167.43MiB；CPUΔ60.61s；句柄488–494/GDI204–210；exit0；产物 `ui_soak_900.*` |
| compact 125% 四窗 soak | sim1366×728；可见界 vs raw 口径厘清；自动帧/资源/稳定 | **PASS（可见界）**：CUA+DWM 可见 bounds main(165,8,1036×704)/float(9,2,623×470)/body(33,26,948×320)/controls(57,25,718×701) 全在界；raw GetWindowRect controls 底733 如实 raw=false；24 采样 auto24/24；WS 最大194.67/Private max167.17MiB；exit0 |
| 工具加固 | ui_soak DWM/sim/原型/exit/--replace；build preflight/PID tmp/README许可/prefix；doc_guard 未来时模式；real_input_probe 入库 | **PASS**：C4/D 扩展用例（测试函数仍 684/源def670）；doc_guard 12文件0命中；real_input_probe py_compile 过、未重试前台（C3仍未验） |
| 便携重建 | 当前 artifact zip/SHA/manifest/解包隔离全验 | **PASS**：plan1,883/130,609,951B；pre-manifest1,886/130,612,174B；post-manifest1,887/130,636,958B；zip **43,053,315B/SHA 491efc72…382ac1b/1,887 entries**；verify_ok；解包+投毒PYTHONPATH+`-sE` info/selfcheck 全过；C4 e4f99069 为历史 |
| 本轮门禁/收据 | 提交后全量 gate/aux/无字体/clean-clone/复核；release_check strict 新 hash | **PASS**：`7f5f9a2` gate **684 passed/358.26s/四项388.5s/AV149/exit0@04:56:35**；`9f40621`（docs/注记）aux exit0、无字体 **204 passed,5 skipped/21.63s**；clean-clone `9f40621` zip10,768,969B/tracked4104/initial4106/collect684(1.81s)/focused192(22.1s)/fast30.3s/demo10.7s 全exit0；**reviewer-e Addendum-2：0 Blocker/0 剩余 Major；M1/M2 闭环**；收尾 doc_guard/ci docs/release_check strict 见入口§10；不外推小时级/多主题/真实菜单交互；不发布 |

## Post-RC 扩展验证（m119/m120；不发布）

| 验收项 | 判据 | 当前结果 |
|---|---|---|
| full CI 实跑 | `ci_local --layer full` 9步 rc0/总时/日志 | **PASS 516.3s exit0**（doc_guard0.05/consistency0.72/doc_audit1.62/pytest_full356.32/verify_all21.25/verify_lv10.29/verify_evening112.65/selfcheck2.87/demo_fast10.53） |
| 1800s 四窗 soak | 360 采样；4窗稳定/在work；auto连续；资源平台；exit0 | **PASS**：auto360/360；WS193.05→194.95/最高195.16MiB；Private最高167.76MiB；CPUΔ109.8s；句柄487–493/GDI204–209；exit0；`ui_soak_1800.*` |
| 600s forest 四窗 soak | 120 采样；同四窗稳定；auto连续；资源；exit0 | **PASS**：auto120/120；WS193.45→194.96/最高195.51MiB；Private最高168.17MiB；CPUΔ35.21s；exit0；`ui_soak_forest600.*` |
| E4-lite 可选读表 | 只读 watch 服务表 120×56；P-cold/P-resume；资产不变；不改 Phase A 结论 | **阴性补充**：P-cold 读4,355/写1,256（读地址仅4真登记槽0-based7/8/16/39=1-based8/9/17/40）；P-resume10M读0写0；资产不变；静态字面量0；见m120 |
| 3600s 四窗 soak（m121） | 720 采样；4窗稳定/在work；auto连续；内存/句柄/GDI平台；exit0 | **PASS**：auto720/720；WS197.00→197.87/最高198.48MiB；Private最高168.77MiB；CPUΔ217.73s；GDI204–210；句柄初始639→回落540平台（min539/max639非增长）；exit0；`ui_soak_3600.*` |
| C3 重试（m121） | 一次前台探针；模拟点击；系统输入审批/交接；不绕过 | **仍未验**：activate 后 Win32 实测探针到前台；窗口定向模拟点击不达 Tk（无 INPUT）；`useSystemInput:true` 等待审批30s超时未执行；未重试/未自写SendInput/未绕过；watchdog 关闭无残留；C3 口径不变 |
| compact125 1800s soak（m122） | 360 采样；compact125 四窗；可见界在 sim1366×728；auto连续；资源；exit0 | **PASS**：auto360/360；visible main[165,8,1036×704]/float[9,2,623×470]/body[33,26,948×320]/controls[57,25,718×701] 稳定在1366×728；raw=false 如实（不可见边框）；WS193.17→194.96/最高195.00MiB；Private最高167.32MiB；CPUΔ107.86s；句柄487–493；exit0；`ui_soak_compact125_1800.*` |
| forest 3600s soak（m123） | 720采样；四窗forest；raw/可见稳定在work；auto连续；资源平台；exit0 | **PASS**：auto720/720；WS192.86→194.61/最高194.77MiB；Private最高167.26MiB；CPUΔ214.44s；GDI204–210；句柄487–499（平台非持续增长）；exit0；`ui_soak_forest3600.*` |
| 边界 | 不外推/未发布/测试计数 | 保持684/源def670；仅本机 `--auto`，不证明更长时间/其他主题组合/真实菜单交互/真实DPI；C3仍未验；不外推跨轮绝对内存；未发布 |
