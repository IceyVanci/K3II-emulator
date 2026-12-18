# PENTAX K-3 II 固件模拟器 · 当前入口 v31.0（2026-12-19 清晨场 · GFX 对标窗口显示：Control Panel #20 JPEG 像素/品质联动）

> **最新入口**（优先于 [v30.0 入口](PENTAX-K3II-当前入口-v30.0-2026-12-19.md)、[v29.0](PENTAX-K3II-当前入口-v29.0-2026-12-19.md)、[v28.0](PENTAX-K3II-当前入口-v28.0-2026-12-19.md)、[v27.0](PENTAX-K3II-当前入口-v27.0-2026-12-19.md) 及更早）。
> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；取本机时间、11:30 前持续推进不早停）。计划 [自主长程计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)。
> 上一段：[收口 v30.0](PENTAX-K3II-收口-v30.0-2026-12-19.md)（自动整理/全部开关；`c713583`；611 tests）；本轮 **613 tests**；报告 `_analysis/m98_v31_panel_jpeg20.md`。

## 0. 现在是什么

- Control Panel **#20 JPEG Recorded Pixels / Quality** 加入 v27 changed-only 宿主联动：`jpeg_pixels` changed → A/LV #20 显示 host 值（14M/6M/2M，替换示例 `L`）；`jpeg_quality` changed → 示例 3 颗星换成品质文字（BETTER/GOOD）；**未改仍 L + 3 星（默认逐字节不变）**；只改一个时另一个保持示例。
- `PANEL_HOST_KEYS` 增 `jpeg_pixels`,`jpeg_quality`；A/LV 字段映射 #20；caption/info 自动（`JPEG Pixels / JPEG Quality`）；C 的 #20 是 FHD/30p 视频字段，不受 jpeg 影响。
- 3 张动态 PNG `docs/images/k3ii-v31-panel-*.png`（A 14M+GOOD、LV 6M+BETTER、A 2M only）；#20 文字不溢出。
- **诚实边界**：changed-only 宿主绘制示例（host default 24M/BEST 未改时面板仍 L+星；不反推相机设置）；品质=文字非星数；像素显示 host 值非 L/M/S；无固件/镜像/检查点/引擎改动；无图像后处理。
- 测试 **613**（611 +2：test_ui_panel_hostsync 新 2）；focused **123 passed**；无字体 **118 passed, 5 skipped**。

## 1. 怎么看

1. 控制窗/主窗参数台改 `JPEG 像素`（14M/6M/2M）或 `JPEG 品质`（BETTER/GOOD）→ 主窗按 `DISP/KEY8F` 到 Control Panel（A/LV）；#20 显示对应像素值/品质文字，caption 末尾 `宿主改值格：JPEG Pixels / JPEG Quality`。
2. 4WL/4WR 切 A→LV 同布局都生效；C 变体不映射 jpeg（#20=FHD/30p 视频字段）；reset/恢复手册示例 → 默认 `L + 3 星` 与默认 caption。

## 2. 验证摘要

- `test_ui_panel_hostsync.py` +2（13 → 15 tests? 现文件含 5 tests）：catalog/映射/caption/默认与同示例字节；A 6 组改值互异且 ≠默认；C 忽略；RealStatusSource A→LV→C→A/2M/GOOD→像素回 24M（overrides 只剩 jpeg_quality）→reset 全链路。
- collect **613** / 源 def **599**；focused **123 passed**；无字体 **118 passed, 5 skipped**；既有默认 hash/文字金标不变。
- 3 张 PNG `k3ii-v31-panel-a-jpeg20-host.png`（`F67A6DFF…9403`）、`…-lv-jpeg20-host.png`（`B21AC114…1F76`）、`…-a-jpeg2m.png`（`C822DD8C…A389`）。
- 全量 gate（613）/verify/clean-clone/文档门禁：见 [收口 v31.0](PENTAX-K3II-收口-v31.0-2026-12-19.md) / 推进记录。

## 3. 文档地图

- v31.0：本入口、[收口 v31.0](PENTAX-K3II-收口-v31.0-2026-12-19.md)、报告 `_analysis/m98_v31_panel_jpeg20.md`、图片 `docs/images/k3ii-v31-*.png`。
- v30.0：[收口 v30.0](PENTAX-K3II-收口-v30.0-2026-12-19.md)（`c713583`；自动整理/全部开关；611）；v29：[收口 v29.0](PENTAX-K3II-收口-v29.0-2026-12-19.md)；v28：[收口 v28.0](PENTAX-K3II-收口-v28.0-2026-12-19.md)。
