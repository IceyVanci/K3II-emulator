# PENTAX K-3 II 固件模拟器 · 当前入口 v26.0（2026-12-19 凌晨场 · GFX 对标窗口显示：UI 配色主题 + 整理窗口）

> **最新入口**（优先于 [v25.0 入口](PENTAX-K3II-当前入口-v25.0-2026-12-19.md)、[v24.0 入口](PENTAX-K3II-当前入口-v24.0-2026-12-19.md) 及更早）。
> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；取本机时间、11:30 前持续推进不早停）。计划 [自主长程计划 v24.0（02:25→11:30）](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)。
> 上一段：[收口 v25.0](PENTAX-K3II-收口-v25.0-2026-12-19.md)（控制窗+快捷键；代码 `6378556`；585 tests）；本轮 **593 tests**；报告 `_analysis/m90_m92_v26_ui_theme.md`；进度 [自主推进 v24.0](PENTAX-K3II-自主推进-v24.0-2026-12-19.md)。

## 0. 现在是什么

- **4 套宿主 UI 配色主题**：`origin` 暗金（默认）、`daylight` 暖纸浅色、`nordic` 冷雾浅色、`midnight` 深蓝青；`run_ui.py --ui-theme …` 启动选择；主窗/面板焦点 **F9** 或控制窗 `界面配色：…` 按钮运行中循环。只重着色**宿主 Tk 窗口**（背景/文字/边框/表盘/Canvas 图元/ttk Notebook Tab），**PIL 示意屏/宿主镜像像素与图片文件不变**；body 画布保留 body 主题（dark/studio）。
- **整理窗口**：主窗工具栏第 4 个按钮 `整理窗口`（三面板按钮之后）、控制窗 `整理窗口`、**F10**；重排已开面板并状态栏说明；无面板时提示先开面板。
- **排布自适应**：`arrange_panels` 高屏三面板总高只差几像素时先收紧列内 gap（8→≥3）/margin（4→≥2）再套 `arrange_positions` 右列/左列/下方/兜底；控制窗快捷键提示在窄窗用紧凑行（完整 11 项仍由 `shortcut_hint`/测试保留），控制窗恢复 450×658，不再把右列总高撑破 1440。
- 主窗新增 `整理窗口` 按钮 + 帮助增加 F9/F10 行 → 实测 **1036×1240**（v25 971×1233）；控制窗 450×658；四窗在 origin/daylight/midnight 三主题下 CUA 实测无重叠（bottom 1436 ≤ 1440，main right 与面板 gap 14，列内 gap 8）。
- **诚实边界**：全部是宿主窗口/配色/宿主示意值；非固件/机内状态、不写检查点/镜像/引擎；不做真实 AE/AF、不含图像后处理/光学/音频/六面/主题包；UI 配色不持久化（启动参数或 F9），非 GFX 主题复刻；按钮保留系统外观。
- 测试 **593**（585 + 8：`test_ui_ui_theme` 3、`test_ui_ui_theme_app` 3、`test_ui_panels` +2）；focused **103 passed**；无字体 **98 passed, 5 skipped**。

## 1. 怎么用

1. 默认（origin 暗金）：`python run_ui.py --realscreen --float-monitor --body-window --controls-window`；工具栏：`抓一帧 恢复 自动 浮动屏幕 机身窗 控制窗 整理窗口`。
2. 配色：启动加 `--ui-theme daylight` / `nordic` / `midnight` / `origin`；或在主窗/任一宿主面板有焦点按 **F9** 循环；或点控制窗 `界面配色：…（点此切换）`。切换只换宿主窗口配色，示意屏内容/截图源文件不变。
3. 整理：点工具栏/控制窗 `整理窗口` 或按 **F10**；按主窗位置与屏幕重排；高屏三面板会自动紧排（gap≥3、margin≥2）。
4. 同样支持 v25 的 F5 抓帧 / F6 浮屏 / F7 机身 / F8 控制窗 / `[ ]` 前拨轮 / `, .` 后拨轮 / Ctrl+R 恢复；帮助与完整快捷键表已更新；控制窗窄提示为紧凑版。

## 2. 验证摘要（v26.0 提交前）

- 新/改测试：`test_ui_ui_theme.py` 3、`test_ui_ui_theme_app.py` 3、`test_ui_keybindings.py`（11 行/F9/F10/compact_hint/分发）、`test_ui_panels.py`（+2 自适应 gap/clamp 与 `--ui-theme` 文案）、`test_ui_controls_panel.py`（theme/arrange 按钮/无能力安全）；collect **593**（源 def 579）。
- focused **103 passed**（31+10+10+9+11+5+4+2+10+5+3+3）；无字体 **98 passed, 5 skipped**。
- 隐藏 Tk smoke `_analysis/refs/v26_theme_smoke.py` 通过（见报告 §3）：4 主题循环色值、F9/F10、状态栏、新面板当前主题、初始 midnight。
- 真实窗口 CUA：origin (main 33,26,1036,1240；float/body/controls x1083 y10/458/778；widths 515/658/450；h 440/312/658)；daylight main (163,156) x1213；midnight main (137,130) x1187；三主题无重叠。
- 截图 8 张 `docs/images/k3ii-v26-*.png`（origin 2、daylight 4、midnight 2；sha 见报告 §2）。
- 全量 gate（593）/verify/clean-clone/文档门禁：在本轮收口前跑，结果见 [收口 v26.0](PENTAX-K3II-收口-v26.0-2026-12-19.md) / 推进记录。

## 3. 文档地图

- v26.0：本入口、[收口 v26.0](PENTAX-K3II-收口-v26.0-2026-12-19.md)、报告 `_analysis/m90_m92_v26_ui_theme.md`；截图 `docs/images/k3ii-v26-*.png`。
- v25.0：[收口 v25.0](PENTAX-K3II-收口-v25.0-2026-12-19.md)（`6378556`；控制窗 + 快捷键；585 tests）。
- v24.0：[收口 v24.0](PENTAX-K3II-收口-v24.0-2026-12-19.md)（`2872bac`；WindowLayout/浮动窗/机身窗；572 tests）。
