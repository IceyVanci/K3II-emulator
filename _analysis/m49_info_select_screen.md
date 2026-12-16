# m49：路线 A 第三态 —— Shooting Info Display selection（取景器 4 选项；DISP 三态循环）（2026-12-17 03:0x–03:1x 本机）

> 依据：`_analysis/m47_routea_manual_next.md` §2.1 / §4.1（推荐下一屏）；手册 PDF p.15（印刷 p.13，txt 999–1045）文字表；缩略图 PDF p.12（印刷 p.10，txt 556–563）。
> 本轮 v18.0 G3（m49）。前置：m48（50f370d，数据/文案更正）。

## 0. 一句话

在 `realscreen.py` 新增第三屏 `render_info_select()`（480×320：压暗的状态屏为底 + 居中圆角浮层 + 标题 "Status Screen" + 4 个选项图标横排），常量取手册 印刷 p.13（PDF p.15）原文；`RealStatusSource` 的 `KEY8F` 改为 **三态循环 status → panel → select → status**；每态有独立 caption / info["source"]。**仅显示**：C/D 选择、E 确认不实现、不绑其它键假选择。

## 1. 手册依据

- 手册 印刷 p.13（PDF p.15）"Shooting Info Display selection screen"（txt 999–1045）：
  - 进入：「You can change the type of information displayed in standby mode by pressing G while the control panel is displayed. Use CD to select the type and press E.」
  - **When shooting with the viewfinder（4 项，本屏实现的版本）**：`Status Screen` / `Electronic Level` / `Display Off` / `Electronic Compass`
  - **When shooting with Live View（2 项，仅存常量、未画）**：`Standard Information Display` / `No Information Display`
  - 手册的表按「取景器 / Live View」分两组，**不是同一屏 6 项**。
- 版面：PDF p.12（印刷 p.10）缩略图显示：主体仍是状态屏，居中偏下深色浮层：标题行（示例选中 "Status Screen"）+ 下方 4 图标横排；第 1 个为列表/网格图标（高亮）。缩略图很小，图标/位置为**近似**。

## 2. 实现（k3ii/ui/realscreen.py）

| 新增/改 | 内容 |
|---|---|
| `INFO_SELECT_VIEWFINDER` | `("Status Screen", "Electronic Level", "Display Off", "Electronic Compass")`（原文） |
| `INFO_SELECT_LIVEVIEW` | `("Standard Information Display", "No Information Display")`（原文；仅常量，未画） |
| `CAPTION_SELECT` | `背屏：Shooting Info Display selection · 按官方手册 印刷 p.13（PDF p.15）取景器 4 选项示意（宿主绘制 · 仅显示、未实现 C/D/E 选择 · 非固件像素）` |
| `render_info_select()` | 480×320：`render_status()` 压暗（alpha 150/255）→ 浮层框 (56,84)-(424,242) → 标题 "Status Screen"（18pt）→ 4 个图标（网格/水平仪圆/斜杠屏框/罗盘指针；第 1 项高亮底衬）→ 4 个标签（7pt）→ 底部宿主注 `host drawn · manual print p.13 (PDF p.15) · display only (C/D/E not implemented)`（ASCII，避免 Arial 无中文变 tofu） |
| `RealStatusSource` | `PAGE_ORDER=("status","panel","select")`、`CAPTIONS`、`SOURCES`；初始仍 status、caption=CAPTION；`handle_key("KEY8F")` 循环三态并换 caption；其它键（含 4WU/4WD/4WL/4WR/4WOK/KEY90 等）一律 False；`_render` 显式三分支（未知页抛 ValueError）；select 的 info 加 `options`（4 项）与 `select_implemented: False` |
| `_demo()` | 多存一张 `k3ii_realscreen_select.png` |
| `run_ui.py` | --realscreen help / 模式行 / docstring：三屏（印刷 p.10/12/13 ↔ PDF p.12/14/15）与三态循环说明 |

未改：没有新增任何按键/绑定；不绑 KEY90/KEY91/四向/4WOK 到选择屏；选择/确认交互不做（诚实边界）。
预览（gitignored 本机）：`_analysis/refs/m49_select_preview.png`、`m49_panel_preview.png`、`m49_status_preview.png`（03:09 生成并肉眼看过：select 清晰；panel 长名仍按旧逻辑截短带 "." —— 属显示打磨项，数据已为原文；状态屏右下重复电池已删）。

## 3. 测试（tests/test_ui_realscreen.py，5→7→8 条）

- 改 `test_disp_toggles_status_and_control_panel` → `test_disp_cycles_status_panel_and_info_select`：
  - 初态 status/CAPTION → KEY8F → panel（CAPTION_PANEL、控制面板）；→ KEY8F → **select**（CAPTION_SELECT、含 "Shooting Info Display" / "仅显示" / 印刷 p.13 / PDF p.15；info options == 4 项原文、select_implemented False、source 双标）；→ KEY8F → status/CAPTION；
  - 其它 10 个别键（含四向/4WOK/KEY90）不改页。
- 新增 `test_info_select_screen_renders_manual_options`：4+2 项原文 golden；`render_info_select()` 480×320 RGB；两次渲染逐字节相同；非空图。
- （m48 的 golden 28/26 与 caption 双标测试保留。）

## 4. 实测（本机）

- `pytest tests/test_ui_realscreen.py -q -o addopts=` → **8 passed**（0.19 s）。
- `pytest --collect-only` → **513 tests collected**（512 + 1）。
- `run_ui.py --selfcheck` → 4 源全 OK，exit 0（初始 status 仍 480×320）。
- `check_all --fast` → 见提交前复测（33s 级）；consistency 513 同步后一致。
- 预览图肉眼核对（见 §2 末）。

## 5. 诚实边界

- 第三屏只是**显示**：C/D 选择与 E 确认未实现；不声称可操作。手册里该屏由 G(INFO) 进入，本实现由固件名 DISP 的 KEY8F 第三态到达 —— 是「显示切换」字面的**宿主界面演示**，DISP 是否就是手册 INFO 键仍未实机证实。
- 图标、位置、标题字形是宿主近似（缩略图很小），非像素级复刻、非固件像素、非真机截图。
- 4 选项标签/2 项 Live View 标签是手册原文；不把 Live View 的 2 项画进这屏（手册分开的两组）。
- 未改 m45/m47 历史报告原文。
