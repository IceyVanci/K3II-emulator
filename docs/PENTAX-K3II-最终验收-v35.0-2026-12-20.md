# PENTAX K-3 II 固件模拟器 · 最终验收 v35.0（2026-12-20 长程目标）

> 逐阶段追加；当前为 Phase B（Menu P2）验收记录。全流程不发布；发布需用户另行明确授权。

## Phase B（Menu P2）验收

| 验收项 | 判据 | 当前结果 |
|---|---|---|
| 5 类 14 页签目录 | A1–A4/B1/C1/D1–D4/E1–E4、B2/C2 不存在 | PASS（模型/测试/信息字段） |
| 手册数据核对 | 91 顶层/60 组内行，对照 PDF 渲染页 | PASS（m106 + 数据测试；Category 合计 Rec 26/51、Playback 6/4、Movie 7/0、Set-up 25/5、Custom 27/0） |
| 根页切页签 | 4WL/4WR 跨 14 页签循环、重置首行/清提示；子菜单不切页签 | PASS（模型+realscreen+hidden Tk smoke） |
| 可调子菜单 | 仅 Image Capture Settings 4 项；前 3 接 HostParams；RAW 仅 PEF 提示；确认/取消 | PASS |
| 只读子页 | 13 个 detail 组；4WU/4WD 选；4WL/4WR/4WOK 不改值；MENU 回 root | PASS（含 13 行 E-Dial 窗口） |
| Playback 内 MENU | B1 起；退出恢复 page/caption/movie/浮层状态 | PASS（定向测试+13 来源等价类 BFS） |
| 旧行为/像素 | 旧四屏/Playback 像素不变；键条 13 键；主窗 main_size 不变 | PASS（旧测试保持；BFS；旧 PNG 断言） |
| 测试 | collect 646（+12）；19 UI focused 154 passed；无字体 166 passed, 5 skipped | PASS |
| 全量 gate | 646 passed / 0 skipped / 1 warning in 416.35s；四项 457.9s；AV 149；exit 0（`m108_gate_v35_b.txt`） | PASS |
| 辅助验证 | verify_evening / selfcheck / demo exit 0；隐藏 Tk click smoke 通过 | PASS |
| 文档/门禁 | README+入口+收口+推进+验收；doc audit/consistency；clean-clone | doc audit 0 未解释/consistency 一致 PASS；clean-clone 待跑 |
| 独立复核 | reviewer-v30 通过、无未闭环 Blocker/Major；发现项修复并复跑 | 待做 |

边界：宿主演示菜单，非固件像素/非真机菜单树/非实时设置；图标型/长句默认/命名异常已披露；不改固件/镜像/检查点/引擎；未发布。
