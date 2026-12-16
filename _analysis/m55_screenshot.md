# m55：--realscreen 真窗口截图 + 交付图（2026-12-17 03:29 本机）

- 命令：`& $PY -u run_ui.py --realscreen --screenshot docs\images\k3ii-realscreen-window.png`
  - 实测输出：`已截图 docs\images\k3ii-realscreen-window.png（798x540 客户区）`；耗时 ~7 s；exit 0。
  - 图内容（已目视）：窗口标题栏被排除（`GetClientRect+ClientToScreen+ImageGrab`，run_ui 的既有 `--screenshot` 路径，非合成）+ 工具栏「抓一帧/恢复/自动」+ 状态栏（boot=checkpoint / ticks / fw_tick / stop=max-instructions / frames=0 / keys=clean）+ Status Screen（m53 版）+ caption「背屏：K-3 II 状态屏 · 按官方手册 印刷 p.10（PDF p.12）版式近似复刻（宿主绘制 · 数值为手册示例，非固件像素）」+ 键条（AF / S1 半按 / S2 全按 / DISP / MENU / KEY91 / 第二行 LIVE）。
  - 说明：这是 **UI 窗口真实截图**（Tk 客户区），但屏幕里的内容仍是宿主 PIL 绘制的近似示意（非固件像素）。
- README §0.5.2 加了此图；入口/推进记录补一句。
- 未改代码/测试（518 collected 不变）；consistency/doc audit 复跑见提交前。
