# PENTAX K-3 II 固件模拟器 · 当前入口 v33.0（2026-12-19 清晨场 · GFX 对标窗口显示：forest 第 5 套配色 + 机身窗标题随面 + 复核细节）

> **最新入口**（优先于 [v32.0 入口](PENTAX-K3II-当前入口-v32.0-2026-12-19.md)、[v31.0](PENTAX-K3II-当前入口-v31.0-2026-12-19.md)、[v30.0](PENTAX-K3II-当前入口-v30.0-2026-12-19.md)、[v29.0](PENTAX-K3II-当前入口-v29.0-2026-12-19.md) 及更早）。
> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；取本机时间、11:30 前持续推进不早停）。计划 [自主长程计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)。
> 上一段：[收口 v32.0](PENTAX-K3II-收口-v32.0-2026-12-19.md)（记住窗口位置 + reviewer-v30 修复；`3c80a3d`；619）；本轮 **620 tests**；报告 `_analysis/m100_v33_forest_title.md`。

## 0. 现在是什么

- **forest 第 5 套宿主 UI 配色**（森绿暗色）：`--ui-theme forest` 或 F9 循环 origin→daylight→nordic→midnight→**forest**→origin；`UI_THEMES` 5、`UI_THEME_LABELS['forest']='forest 森绿暗色'`；只换宿主 Tk 颜色，不改 PIL 示意屏/镜像/固件。
- **机身窗标题随显示面**：`body_window_title(face)`（BODY_FACE_TITLES）；all=`…机身窗（宿主示意 · 三面）` 保持 v24 原文，单面= `…正面/背面/顶面`；`_build`/`set_face`（按钮/F11/隐藏同步）都更新；`build` all 与 BodyPanel.TITLE 一致。
- **reviewer-v30 addendum 2 Minor 修复**：① `记住窗口位置` 按 `_save_ui_prefs()` 返回给准确文案（无 `--prefs-file`/写失败→『仅本次会话…未配置 --prefs-file 或写入失败，重启不恢复』）；② `_window_positions` 改为 **merge**（保留当前不可见面板旧位置）；③ 补 Float `_on_scale`/Body `set_face` auto 门控单测（+1）。
- **诚实边界**：forest 仅宿主配色；标题是 Tk 窗口标题文本；无固件/镜像/检查点/引擎改动；无图像后处理；v32 行为（positions auto 关才生效等）不变。
- 测试 **620**（619 +1 gating test；源 def 606）；focused **130 passed**；无字体 **125 passed, 5 skipped**；2 张 forest 截图。

## 1. 怎么用

1. `python run_ui.py --realscreen --ui-theme forest`（或主窗/面板按 F9：origin→daylight→nordic→midnight→forest→origin）；控制窗 `界面配色` 也会显示 forest。
2. 开机身窗 F7，点 `面：…` 或 F11：标题随面变为 `…正面/背面/顶面/三面`；单面提示、镜像/肩屏/内存同 v29–v32。
3. 自动整理关 + 记住窗口位置（v32）流程照旧；现在无 prefs 文件时会明说『仅本次会话…不落盘』；记住可见面板不会删掉此前隐藏面板的记忆位置。

## 2. 验证摘要

- 隐藏 smoke `v33_theme_title_smoke.py`：forest 循环/背景 `#0e1712`/accent `#7ad39a`/状态『forest 森绿暗色』；标题 三面→正面→背面→顶面→三面。
- 真实 CUA：`--ui-theme forest --body-window --body-face back` → main(33,26,1036,1240)、body(1083,57,526,312)，标题 `PENTAX K-3 II · 机身窗（宿主示意 · 背面）`；截图 `docs/images/k3ii-v33-forest-main.png`（`7A78D38E…B1B8`）、`k3ii-v33-forest-body-back-title.png`（`1CF33AD5…4AF`）。
- collect **620** / 源 def **606**；focused **130 passed**；无字体 **125 passed, 5 skipped**。
- 全量 gate（620）/verify/clean-clone/文档门禁：见 [收口 v33.0](PENTAX-K3II-收口-v33.0-2026-12-19.md) / 推进记录。

## 3. 文档地图

- v33.0：本入口、[收口 v33.0](PENTAX-K3II-收口-v33.0-2026-12-19.md)、报告 `_analysis/m100_v33_forest_title.md`、截图 `docs/images/k3ii-v33-forest-*.png`、复核 `_analysis/m99_review_v32_addendum.md`。
- v32.0：[收口 v32.0](PENTAX-K3II-收口-v32.0-2026-12-19.md)；v31.0：[收口 v31.0](PENTAX-K3II-收口-v31.0-2026-12-19.md)；v30.0：[收口 v30.0](PENTAX-K3II-收口-v30.0-2026-12-19.md)；v29.0：[收口 v29.0](PENTAX-K3II-收口-v29.0-2026-12-19.md)。
