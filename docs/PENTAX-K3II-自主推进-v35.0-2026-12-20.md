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
| 02:12+ | C2 收尾 | 文档+m111；提交；全量 gate；辅助/无字体；clean-clone；reviewer-v35-c2 | 进行中 |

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

## 3. Phase A 并行侦察（只读子代理，00:04–00:20）

- 产出 `_analysis/m107_phase_a_scout.md`：确认 14 站点 0 命中闭环、表 A 39 等待者仅 8 匹配/31 零匹配、服务槽 120 中 4 真登记/116 桩、显示三兄弟零投递、display driver handle -1、C-Core 诊断 2M 非真机语义等；给出 E1–E4 最小可证伪实验与回退建议。仅为只读报告，未运行任何新模拟器实验，不声称解锁。

## 3b. Phase C 并行侦察（只读子代理，00:30–00:46）

- 产出 `_analysis/m109_phase_c_recon.md`：实测 Tk DPI awareness=0、work area 2560×1392（任务栏 48px）而 arrange_panels 用 1440；小屏 1366×768/1280×720 三面板 fallback 压主窗/越界；要求无 DPI/minmax/滚动。**发现 v35 P2 初版 menu root req 1240×1310 > 主窗 1034×1293、caption 1220 会横切** → 已触发本轮修（见上表）；提出 C1 viewport 纯逻辑/workarea/--ui-scale/--ui-info → C2 scroll host/小屏策略 → C3 SendInput 真实输入 smoke → C4 便携目录评估+30/90/300s soak；PyInstaller 未安装，首选离线完整 CPython+Tk 目录 zip（非 embeddable），运行期依赖 unicorn+Pillow，p0_image.bin 必需，boot.k3s 可选。仅评估，未安装/未发布/未运行长稳。

## 4. 待办（滚动）

- [x] B-1：reviewer 修复后最终 gate（648 passed/385.76s）/ 辅助 / clean-clone / reviewer addendum（0 Blocker/0 新 Major）；收据提交后完成。
- [ ] C：响应式/DPI 适配设计；真实输入 smoke；便携打包评估；长稳/性能。
- [ ] A：按 m107 的 E1–E4 做只读时间盒实验（不改固件/镜像/检查点/引擎）。
- [ ] D：工程化（文档抽数/CI/发布准备，不发布）。
- [ ] 09:30 到点收尾汇总。
