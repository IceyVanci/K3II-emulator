# PENTAX K-3 II 模拟器 · 自主推进记录 v22.0（2026-12-18 晚场）

> 触发：用户 20:21 本机试测反馈（按键说明不足；缺参数调节；按键/波轮还不够）。goal `goal-ab70f9a2-393d-43a8-8dec-10630b484006`。
> 基线：v21.0 代码/测试 a8c0c18（536 tests）；本轮工作树（提交见 git log -1）。

## 时间线（本机 Get-Date）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 20:21 | 用户反馈；新 goal v22；检查 v21 收口后 HEAD 899229f clean、536 tests | 本记录 |
| 20:22–20:35 | 设计/实现 v22：`HostParams`（4 参数/范围/默认/步进/映射）；`render_status/liveview/info_select` 可选 values（默认 hash 不变）；RealStatusSource 接线/info/帮助文本；TkApp 常驻帮助框 + 参数台 + 滚轮 + 状态栏；keylabels 通用帮助；run_ui help；+5 tests（541） | `_analysis/m77_ui_help_params.md` |
| 20:32–20:35 | 启动新 UI：CUA 截图确认说明框/参数台；真鼠标点击 `快门速度 +` → frame sha `efca484d9370`→`c9d73ea3f1d7` 匹配动态 render；保存 `docs/images/k3ii-realscreen-window-v22.png` | 本轮实测 |
| 20:37–20:45 | **全量 gate（541）**：541 passed, 0 skipped, 1 warning in 405.41 s；四项 440.8 s；AV 148；exit 0 | `_analysis/m77_gate_full_541.txt` |
| 20:38– | 重开 v22 窗口（PID 4016，800×907）供用户测试；期间未关闭 | 进程/截图 |
| 20:46–20:48 | `verify_evening` exit 0 / 全部通过；`run_ui --selfcheck` 全部通过；`demo --fast` exit 0 | `_analysis/m77_verify_evening.txt` |
| 20:49–20:51 | 文档：报告/收口/计划/入口 v22/README/审计+v21 入口横幅；doc audit/consistency 通过；提交 **86babac**；**final clean-clone**：3888=3886+2，collect541/selfcheck/focused 51/fast33.9/demo0 | `_analysis/m77_clean_clone_v22_final.md` |

## 完成项

- **A1 按键说明**：常驻说明框；上下文随 page/panel_variant/Playback 页更新；11 键逐键说明；无动作项；不可点提示；非 realscreen 通用兜底。
- **A2 参数调节台**：快门速度/光圈/ISO/曝光补偿，−/+ 与滚轮；恢复手册示例；Status/LiveView/Info selection 动态重绘；未调整默认逐字节不变。
- **A3 验证/文档**：541 tests；36 focused；无字体 31+5 skip；全量 541/405.41s/440.8s/AV148；verify 全部通过；doc audit/consistency 一致。

## 未做/边界

- 参数台仅宿主示意值（非固件/机内状态、不保存、不写检查点）；Control Panel/Playback 仍手册示例；EV 条/图标静态；屏幕弧线/拨盘不可点。
- 未改引擎/固件/镜像/基线；未重跑 v22 3× soak（v21 e67 3/3 覆盖引擎；v22 仅宿主 UI）；clean-clone 可选。
- Tk 布局无自动像素测试；以 CUA 截图、真点击、TkApp 接线单测验证。
