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
| 00:42+ | B-1 收尾 | 文档填数；clean-clone；等 reviewer-v35-b；Phase C 侦察 | 进行中 |

## 2. 关键决策与发现

- **PDF 渲染页 > 文本层**：m106 发现 `k-3-2.txt` 的字形错映射（P→G、U1/U2/U3→O/P/Q、Tv/Av/P LINE→I/J/GLINE）与层级列错位；以 PyMuPDF 渲染页核对 A1/A3/A4/D1 等结构，得到 91 顶层/60 组内行。最终数据/门禁以渲染页为准。
- **Custom Setting 页签命名异常**：文本层/既有项目口径 E1–E4；PDF 渲染字形及个别正文似 C1–C4。保留 E1–E4（避免与 Movie C1 冲突），诚实记录异常。
- **BFS 避免乘积爆炸**：P2 菜单内部状态 ~14 页签×行；若从每个可达来源态展开 MENU 内部状态，8s 已 19.6 万状态。改为非菜单态全量 BFS + 13 来源等价类逐一 MENU 进入/退出验证，保留 caption 一致性回归且测试快速通过。
- **P2 导航语义**：根页 4WL/4WR 跨 14 页签循环（宿主替代真机 Q/R）；子菜单 4WL/4WR 改 HostParams；只读 detail 4WL/4WR/4WOK 只提示；Playback 内 MENU 从 B1 起并恢复原 page/caption/内部状态。
- **计划排序**：先 B（高确定性、用户可直接感知菜单）→ C（响应式/真实输入/打包/长稳）→ A（高风险时间盒，m107 侦察已并行完成）→ D/Docs 收口。

## 3. Phase A 并行侦察（只读子代理，00:04–00:20）

- 产出 `_analysis/m107_phase_a_scout.md`：确认 14 站点 0 命中闭环、表 A 39 等待者仅 8 匹配/31 零匹配、服务槽 120 中 4 真登记/116 桩、显示三兄弟零投递、display driver handle -1、C-Core 诊断 2M 非真机语义等；给出 E1–E4 最小可证伪实验与回退建议。仅为只读报告，未运行任何新模拟器实验，不声称解锁。

## 4. 待办（滚动）

- [ ] B-1：全量 gate / verify / selfcheck / demo；commit；clean-clone；reviewer 复核（发现项闭环）。
- [ ] C：响应式/DPI 适配设计；真实输入 smoke；便携打包评估；长稳/性能。
- [ ] A：按 m107 的 E1–E4 做只读时间盒实验（不改固件/镜像/检查点/引擎）。
- [ ] D：工程化（文档抽数/CI/发布准备，不发布）。
- [ ] 09:30 到点收尾汇总。
