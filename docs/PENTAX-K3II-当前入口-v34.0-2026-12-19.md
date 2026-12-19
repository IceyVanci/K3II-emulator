# PENTAX K-3 II 固件模拟器 · 当前入口 v34.0（2026-12-19 下午 · realscreen MENU 按键修复：宿主演示菜单 P1）

> **最新入口**（优先于 [v33.0 入口](PENTAX-K3II-当前入口-v33.0-2026-12-19.md) 及更早；最终验收总览 [v24–v33](PENTAX-K3II-最终验收-v24-v33-2026-12-19.md) 的 v34 增补见本页/收口）。
> 触发：用户测试后反馈「menu 按键仍然无法正常工作」→ 分析根因并给出方案（同上轮回复）→ 用户 2026-12-19 13:56「按照方案进行持续自主推进」。
> 上一基线：v33.0 `3d26ef1`/`f8b8a3c`（620 tests）；本轮 **631 tests**；报告 `_analysis/m102_v34_menu.md`。

## 0. 现在是什么

- `--realscreen` 的 `MENU`（`KEY90`，含机身窗 `back.menu`）**已接通宿主演示菜单**：status/panel/select/liveview 点 MENU 进入 Menu 页（记住原页）；菜单根页 6 项示例 + `Image Capture Settings` 子菜单 4 项；根页 MENU 退出回原页，子菜单 MENU 取消回根页；Playback 内 MENU 暂不接（P2）。
- 菜单页按手册 **印刷 p.19 / PDF p.21** 顶部画面近似（宿主 PIL）：5 类小图标 + 1–4 页签（1 高亮）+ Rec. Mode；6 行：Memory Card Options / Image Capture Settings / AF Assist Light / Digital Filter / HDR Capture / Pixel Shift Resolution；子菜单 4 行：File Format / JPEG Recorded Pixels / JPEG Quality / RAW File Format（PEF 示例）。
- 交互：**4WU 上 / 4WD 下**选条目/子项（循环）；**4WOK** 根页进 Image Capture Settings 子菜单（其它 5 行给 no-subpage 提示）/ 子菜单确认回根页；子菜单 **4WL/4WR** 改 HostParams 的 format / jpeg_pixels / jpeg_quality（±1，端点不动；RAW File Format 仅提示）；**MENU** 取消/退出；DISP/LIVE/PLAY/AF/S1/S2/KEY91 在菜单页不动作。
- 键条 11→**13 键 2 行（7+6）**：第 1 行 AF / S1 / S2 / DISP / MENU / KEY91 / LIVE；第 2 行 PLAY / 4WU 上 / 4WD 下 / 4WL 左 / 4WR 右 / 4WOK；主窗 1036×1308（帮助文案变长 +68；2560×1440 内四窗无叠）；cadence 其它不变。
- 直接键反馈：MENU/宿主界面动作被接住时状态栏改「按键 KEY90：宿主界面动作（无已验证固件折叠快路径，不写固件状态）」；未接住仍是「本页无界面动作」。
- **边界**：宿主演示菜单，非真机菜单树/非完整菜单表（p.22–28 未录）/非固件像素；页签 2–4、4WL/4WR 切页签、其它 5 行子页、Playback 菜单留 P2；只改宿主 HostParams，不改固件/镜像/检查点/引擎。
- 测试 **631**（620+11：新 hostmenu 5 + realscreen_menu 6；源 def 617）；focused **141 passed**；无字体 **136 passed, 5 skipped**（以实际门禁为准）。

## 1. 怎么试

1. `python run_ui.py --realscreen`（或加 `--auto --float-monitor --body-window --controls-window`）。点下排 **MENU** → 主屏变为 Menu 根页（下方按键说明变为 Menu 上下文；caption 标注宿主演示/非真机菜单树）。
2. 点 `4WD 下` 到 `Image Capture Settings`（第二行）→ `4WOK` 进子菜单；`4WD` 选 `JPEG Recorded Pixels`；`4WR 右` 把 24M 改 14M（或 `4WL 左` 回退；值立即写入 HostParams，子菜单右侧值与提示行同步；返回 status/Control Panel 的 changed-only 覆盖也生效）。
3. `4WOK` 确认（回根页，提示 confirmed…）；再 `4WOK` 进子菜单后用 `MENU` 取消回根页；根页 `MENU` 退出回原页（从 panel C 进入则回 panel C；从 Live View 进入回 Live View）。
4. 点 `4WU 上 / 4WD 下` 到其它示例行按 `4WOK` → 仅根页提示（不假装子页）。Playback 内按 MENU 暂不动作。

## 2. 验证摘要

- 隐藏 Tk 点击路径 `_analysis/refs/v34_menu_click_smoke.py`：13 键 rect 两行 y=6/69；按 rect 中心 `_on_key_click` 依次 MENU→4WD→4WOK→4WD→4WR→4WL→4WOK→MENU，page/层/选中/jpeg_pixels 24M→14M→24M/caption/status 全部符合。
- 可见 TkApp 画面（CUA 只读截图；`--realscreen --auto --float-monitor --body-window --controls-window`）：13 键 7+6，四窗无叠（main 1036×1308；float@(1083,10,515,440)；body@(1083,458,790,312)；controls@(1083,778,587,658)）。截图 `docs/images/k3ii-v34-realscreen-13keys-status.png`、`k3ii-v34-menu-root.png`、`k3ii-v34-menu-submenu.png`（含 14M 改值画面；见报告 §3 / sha）。
- 全量 gate（631）/verify/clean-clone/文档门禁：见 [收口 v34.0](PENTAX-K3II-收口-v34.0-2026-12-19.md)、`_analysis/m102_v34_menu.md`。

## 3. 文档地图

- v34.0：本入口、[收口 v34.0](PENTAX-K3II-收口-v34.0-2026-12-19.md)、报告 `_analysis/m102_v34_menu.md`、截图 `docs/images/k3ii-v34-*.png`（3 张）。
- 之前：[最终验收 v24–v33](PENTAX-K3II-最终验收-v24-v33-2026-12-19.md)（含 v34 增补）、[收口 v33.0](PENTAX-K3II-收口-v33.0-2026-12-19.md)、[收口 v32.0](PENTAX-K3II-收口-v32.0-2026-12-19.md)…
