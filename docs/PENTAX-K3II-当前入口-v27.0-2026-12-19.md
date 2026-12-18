# PENTAX K-3 II 固件模拟器 · 当前入口 v27.0（2026-12-19 凌晨场 · GFX 对标窗口显示：Control Panel 宿主联动）

> **最新入口**（优先于 [v26.0 入口](PENTAX-K3II-当前入口-v26.0-2026-12-19.md)、[v25.0](PENTAX-K3II-当前入口-v25.0-2026-12-19.md)、[v24.0](PENTAX-K3II-当前入口-v24.0-2026-12-19.md) 及更早）。
> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；取本机时间、11:30 前持续推进不早停）。计划 [自主长程计划 v24.0（02:25→11:30）](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)。
> 上一段：[收口 v26.0](PENTAX-K3II-收口-v26.0-2026-12-19.md)（UI 配色 + 整理窗口；代码 `1cff3b7`；593 tests）；本轮 **596 tests**；报告 `_analysis/m93_v27_panel_hostsync.md`。

## 0. 现在是什么

- **Control Panel 宿主联动**（A/LV/C 三变体）：未改动时仍是手册示例（默认渲染/既有 hash 逐字节不变）；**changed 的宿主参数**按变体覆盖对应文本格：
  * **focus** → A 的 #16 AF Mode（AF.C/MF；LV 的 #16 是人脸图标不显示文字）；
  * **format** → A/LV 的 #19 File Format（如 RAW+）；
  * **filter**（HDR）→ A/LV/C 的 #9 HDR Capture（`HDR 1/2/3` 显示为 `1/2/3`，`OFF` 同）；
  * **exposure_mode** → C 的 #23 模式字母（P/Sv/Tv/Av/TAv/M/B/X）+ #2 模式全名（Program AE / Sensitivity Priority / Shutter Priority / Aperture Priority / Shutter & Aperture Priority / Manual Exposure / Bulb / Flash X-Sync）。
- 面板 caption 出现宿主改值格时追加 ` · 宿主改值格：<字段名>（仅 changed 项覆盖手册示例）`；无覆盖时原 caption；`info` 增 `panel_host_overrides` 与 `panel_host_fields`（该变体实际覆盖的 host key→字段号）；`RealStatusSource._render('panel')` 据 `host_params.panel_overrides()` 渲染。
- 控制窗的模式拨盘/对焦按钮/拨轮（v25）现在同步反映到 Control Panel：如 C 上拨到 TAv → #2/#23 更新、HDR 1 → #9 显示 1；reset 回手册示例。现有 `TkApp._set_param_value/_step_param/_reset_host_params` 的自动 capture 直接驱动，无需新 app 逻辑。
- **诚实边界**：Control Panel 仍是宿主绘制近似复刻；这些格只是宿主参数 changed-override 的示意值，**不是固件/机内设置、不做图像后处理、不写检查点/镜像/引擎**；未改格保持手册示例（host 默认 format=RAW/filter=HDR AUTO 时面板仍示例 JPEG/OFF）；其它字段（像素/画质/驱动/闪光等）未映射。
- 测试 **596**（593 + 3 `test_ui_panel_hostsync.py`）；focused **106 passed**；无字体 **101 passed, 5 skipped**；4 张动态 PNG 截图 `docs/images/k3ii-v27-*.png`。

## 1. 怎么看

1. `python run_ui.py --realscreen --controls-window`（可叠加 `--float-monitor --body-window --ui-theme daylight` 等）。
2. 主窗按 `DISP/KEY8F` 进 Control Panel（A）；`4WL/4WR` 在 A→LV→C 循环（宿主演示；4WR 前进，4WL 后退）。
3. 在控制窗点模式拨盘（如 TAv/M）或对焦按钮（AF.C/MF），或在主窗拨轮/参数台改 `format`/`filter`/`focus`/`exposure_mode`；Control Panel 对应格更新，caption 末尾出现『宿主改值格：…』。恢复手册示例（按钮/ Ctrl+R）后 caption 复原、像素回默认。
4. 指定 `--ui-theme daylight` 等只换宿主 Tk 配色；Control Panel PNG 的内容/像素与图片文件不受 UI 主题影响。

## 2. 验证摘要（v27.0 收口前）

- 新增 `test_ui_panel_hostsync.py` 3 tests：映射/caption 纯函数；render_panel*/values None/{} 与同示例值字节不变、不同覆盖值产生不同像素；RealStatusSource 全链路（A focus→+format→LV→C→+exposure Tv→reset→LV/A 回默认）与 PNG bytes 对比。
- 既有面板守卫全通过：默认 A/LV/C hash `e0759a4e… / dcf0486b… / acf18b8f…` 不变；文字/矩形/ink 金标调用序列不变。
- collect **596** / 源 def **582**；focused **106 passed**；无字体 **101 passed, 5 skipped**。
- 隐藏 Tk smoke `_analysis/refs/v27_panel_smoke.py` 通过（app 抓帧→PNG→caption_label 更新、bytes 与 render 一致、reset 回默认）。
- 动态 PNG（480×320）：`k3ii-v27-panel-a-host-overrides.png`（`639433E3…0919`）、`k3ii-v27-panel-lv-host-overrides.png`（`EB9FEAEA…2B502`）、`k3ii-v27-panel-c-host-overrides.png`（`2F251C1E…A83A`）、`k3ii-v27-panel-c-mode-m.png`（`06CF975C…5F61`）；目视 #2/#23/#9/#16/#19 文本不溢出。
- 全量 gate（596）/verify/selfcheck/demo/clean-clone/文档门禁：见 [收口 v27.0](PENTAX-K3II-收口-v27.0-2026-12-19.md) / 推进记录。

## 3. 文档地图

- v27.0：本入口、[收口 v27.0](PENTAX-K3II-收口-v27.0-2026-12-19.md)、报告 `_analysis/m93_v27_panel_hostsync.md`、动态 PNG `docs/images/k3ii-v27-*.png`。
- v26.0：[收口 v26.0](PENTAX-K3II-收口-v26.0-2026-12-19.md)（`1cff3b7`；UI 主题/整理窗口；593 tests）。
- v25.0：[收口 v25.0](PENTAX-K3II-收口-v25.0-2026-12-19.md)（`6378556`；控制窗/快捷键；585 tests）；v24.0：[收口 v24.0](PENTAX-K3II-收口-v24.0-2026-12-19.md)（`2872bac`；572 tests）。
