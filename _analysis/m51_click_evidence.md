# m51：真鼠标点击复核（--camera 菜单 10 键 + --realscreen 三态 DISP + LIVE）（2026-12-17 03:16–03:19 本机）

> 目的：把 m46 只实证了 4WD 的「实点」补全（m51 / G5）；同时验证 m48–m50 的新三态与 LIVE 入口。
> 探针（入库）：`_analysis/m51_click_probe.py`；原始输出见下（本报告即摘要；帧副本在 gitignored `_analysis/refs/m51_cam*`、`m51_rs*`）。
> **性质**：UI 事件路径验证（Win32 SetCursorPos + mouse_event 真鼠标）——不是固件行为证据；固件语义仍以 m44/m46 的开关名/采样实测为准。

## 0. 方法（m46 教训后的加固）

- 探针先找主窗（标题 `PENTAX K-3 II 固件模拟器 · 虚拟界面`）与 key_canvas 子窗（TkChild，client 640×132）；按钮中心按与 `app._draw_keys` 相同的 `grid_rects` 参数现算（6 列；两行中心 y=35/98）。
- **每步重新取**窗口/子窗矩形（本轮实测窗口会因状态/标注文字长度改宽并换位：如 camera 键条 x 从 396→454→423；realscreen canvas left 227↔348）。m46 的固定坐标失效原因即此。
- 点前守卫（缺一即 SKIP、不发鼠标事件）：① `GetForegroundWindow()==主窗`（必要时 `ShowWindow(6)`→`ShowWindow(9)`+`SetForegroundWindow` 重试≤3）；② `WindowFromPoint(目标点)==key_canvas` 且 `GetAncestor(wh,GA_ROOT)==主窗`。
- 证据：camera = `_analysis/frame_ui.png` 的 6 条带白占比（sel_band=最大白带）+ mtime + sha256 前 12；realscreen = `_analysis/frame_realscreen.png` sha256 与四个渲染函数的内存 PNG（status/panel/select/liveview）逐一对照（**整图逐字节相同才判页**）+ mtime。
- 时间：本机 `Get-Date` 现算（2026-12-17 03:16:51 → 03:19:36）。

## 1. --camera 菜单键（10 个遗留键 + 4WD 复验）——全部符合 m46 绑定

命令：`python _analysis\m51_click_probe.py --layout camera --save-dir _analysis\refs\m51_cam STATE CLICK:...`
基线：03:16:51 STATE `rows=[0,0.39,0,0,0,0] sel_band=1 sha=b1a12f85450f`（Date Format 选中）。

| 点击 | 时刻 | 坐标(屏幕) | 点击前 → 点击后（sel_band / sha / mtime） | 结果 |
|---|---|---|---|---|
| **4WU 上** | 03:16:51 | (396,860) | band1 b1a12f… 03:16:13 → **band4 351ccbec4516** 03:16:51 | ✅ 上移（0→3 循环到 Text Size） |
| **4WD 下** | 03:17:00 | (454,860) | band4 → **band1** b1a12f… 03:17:00 | ✅ |
| **4WD 下** | 03:17:02 | (423,860) | band1 → **band2** 85a47f75b214 03:17:02 | ✅ |
| **4WD 下** | 03:17:04 | (423,860) | band2 → **band3** ba407c4d5dc0 03:17:04 | ✅ |
| **4WD 下** | 03:17:07 | (423,860) | band3 → **band4** 351c… 03:17:07 | ✅ |
| **4WL 左** | 03:17:16 | (559,860) | 不变（band4 351c… mtime 03:17:07） | ✅ 无动作（只走采样） |
| **4WR 右** | 03:17:19 | (632,860) | 不变 | ✅ 无动作 |
| **4WOK 确认** | 03:17:21 | (738,860) | root band4 → **子页 band1 sha 30437340168a** mtime 03:17:21 | ✅ 进入子页；帧= `.. > Text Size`，条目 Standard/Large/Medium/Low（`refs/m51_cam_c/03_4WOK.png` 已目视） |
| **MENU(KEY90)** | 03:17:23 | (743,797) | 子页 → **root band4 351c…** 03:17:23 | ✅ 返回根页且保留 Text Size 选中 |
| **S1 半按** | 03:17:33 | (454,797) | 不变（351c… 03:17:23） | ✅ 不改页（旧绑定已删） |
| **S2 全按** | 03:17:35 | (557,797) | 不变 | ✅ 不改页（旧绑定已删） |
| **DISP(KEY8F)** | 03:17:37 | (643,797) | 不变 | ✅ 不改页 |
| **AF** | 03:17:39 | (338,797) | 不变 | ✅ 不改页 |
| **KEY91** | 03:17:42 | (853,797) | 不变 | ✅ 不改页 |
| **MENU(KEY90) 根页** | 03:17:44 | (767,797) | 不变（无更上级） | ✅ 不改页 |
| STATE 收尾 | 03:17:46 | — | band4 351c… 03:17:23 | 窗口仍 Tk 前台 |

- 所有 **15 次点击** guard=OK、fg_after=Tk；无 SKIP（15 个存盘帧：`refs/m51_cam*`）。点击序：4WU、4WD×4、4WL、4WR、4WOK、MENU、S1、S2、DISP、AF、KEY91、根页 MENU = 15。
- 结论：**m46 的 10 个遗留键（4WU/4WL/4WR/4WOK/MENU/S1/S2/DISP/AF/KEY91）全部实点复核通过**；4WD 再次实证（4 连点循环）。m46 只有 4WD 的证据补齐。

## 2. --realscreen：DISP 三态 + LIVE（m48–m50 的 UI 路径）

启动：`python run_ui.py --realscreen`（03:18:00 首帧 17937 B；新键条 = 6 直读键 + 第二行 LIVE；caption 双标，窗口截图见下）。命令：`--layout realscreen`。

| 点击 | 时刻 | 坐标 | 点击前页 → 点击后页（sha / mtime） | 结果 |
|---|---|---|---|---|
| STATE | 03:18:12 | — | status 91178efa570e 03:18:00 | 基线 |
| **DISP(KEY8F)** | 03:18:12 | (613,621) | status → **panel 19ac27d0f0ae** 03:18:12 | ✅ |
| **DISP** | 03:18:15 | (609,621) | panel → **select fba7143d9781** 03:18:15 | ✅ |
| **DISP** | 03:18:17 | (598,621) | select → **status 9117…** 03:18:17 | ✅ 三态闭环 |
| **LIVE** | 03:18:19 | (240,684) | status → status（mtime 未变 03:18:17） | ⚠️ 未生效（见下；不计入按键结论） |
| **LIVE** | 03:18:21 | (298,684) | status → **liveview 09a3a2392a17** 03:18:21 | ✅ |
| **LIVE** | 03:18:53 | (348,684) | liveview → **status 9117…** 03:18:53 | ✅ 退出回原页 |
| **LIVE** | 03:18:55 | (227,684) | status → **liveview 09a3…** 03:18:55 | ✅ |
| **LIVE** | 03:18:58 | (348,684) | liveview → **status 9117…** 03:18:58 | ✅ |
| **DISP** | 03:19:18 | (565,621) | status → **panel 19ac…** 03:19:18 | ✅ |
| **DISP** | 03:19:21 | (609,621) | panel → **select fba7…** 03:19:21 | ✅（同时截窗口图） |
| **DISP** | 03:19:34 | (598,621) | select → **status 9117…** 03:19:34 | ✅ |
| STATE | 03:19:36 | — | status 9117… 03:19:34 | 收尾后关窗 |

- **LIVE 首次点击异常（03:18:19）**：守卫通过（WindowFromPoint==key_canvas、fg==主窗），但 frame 未变；该步记录到 canvas left=184（相邻成功步为 227/348），且本轮出现 CUA 通知「窗口被用户或自动程序交互」（可能用户移动/点击窗口，或 Tk 重排竞态）。**原因未确认**；不把它当成 LIVE 键失败证据，也不掩盖。随后 **4 次 LIVE 点击均按预期切换**（03:18:21 进、03:18:53 退、03:18:55 进、03:18:58 退；回原页/原页退出）。LIVE 点击共 5 次 = 1 次未生效 + 4 次成功。
- 03:19:00 的 CUA 截图（当时 status 页）状态栏可见：`矩阵键 LIVE：固件采样 group0 位7 → 按下边沿=0x80 松开边沿=0x80（0x0209BFE8）` → LIVE 走 `tap_matrix` 固件采样路径的直接 UI 证据。
- 03:19:22 CUA 窗口截图（select 页）存 `_analysis/refs/m51_rs_select_window.png`（770×572，gitignored）：浮层 "Status Screen" + 4 图标 + 下面 caption「背屏：Shooting Info Display selection · 按官方手册 印刷 p.13（PDF p.15）取景器 4 选项示意（宿主绘制 · 仅显示、未实现 C/D/E 选择 · 非固件像素）」+ 按钮条（含 LIVE）。
- 页面判定为 sha256 与 render_* 的 PNG **逐字节相同**（四页 hash 均命中，无 unknown）。

## 3. 结论 / 边界

- **G5 达成**：10 个遗留键全部实点验证（另 4WD 复验）；DISP 三态循环与 LIVE 进出实点验证（LIVE 一次异常已记录；**4 次成功**覆盖进出）。
- **m56 计数更正**（diff-reviewer）：原稿误写「14 次点击」「后 5 次成功」→ 实为 camera **15 次**、LIVE 成功 **4 次**；已全处更正（README/入口/推进记录/本报告）。
- 实点仍是 UI 事件路径证据；不证明固件真实按键功能。单次 LIVE 异常原因未确认，不歪曲。
- 结束时进程：kill 掉 `--realscreen` 后台 job 后 `Get-Process python` = 0；窗口已关；日志移到 `_analysis/refs/`（gitignored）。

## 4. 追记（m52/m53 后）

- m52 改 `render_panel`（折行）：panel sha `19ac27d0f0ae → 1b3f115698f8`。
- m53 改 `render_status`（顶栏/EV 标签/ISO 弧线等）：status sha `91178efa570e → cb26651370cb`；以 status 为底的 select sha `fba7143d9781 → 88d332755a23`；liveview 保持 `09a3a2392a17`；**m56** 改 Live View（竖线右移 6px）→ liveview `c17401466729`（其它三页不变）。
- 本报告表里的 sha 是 **03:18–03:19 当时**的事实；`m51_click_probe.py` 的 `rs_pages()` 每次从渲染函数现算期望值，重跑无需改。复跑建议在最终代码冻结后做一次（若桌面空闲）。
- **m59 后（v19.0）**：Status/select 渲染再变——status `cb26651370cb → efca484d9370`、select `88d332755a23 → 714bd8c72b58`、four `15e94501457e`；panel/liveview 不变。探针仍自动取新 sha。
