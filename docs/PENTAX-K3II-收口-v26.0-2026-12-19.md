# PENTAX K-3 II 固件模拟器 · 收口 v26.0（2026-12-19 凌晨场 · GFX 对标窗口显示：宿主 UI 配色主题 + 整理窗口/自适应排布）

> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；持续到 11:30、不早停）。goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`（rev3；objective=v23 收口 + v24+ 窗口显示至 11:30）。
> 计划 [自主长程计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)；记录 [自主推进 v24.0](PENTAX-K3II-自主推进-v24.0-2026-12-19.md)；入口 [v26.0](PENTAX-K3II-当前入口-v26.0-2026-12-19.md)；报告 `_analysis/m90_m92_v26_ui_theme.md`；上一段 [收口 v25.0](PENTAX-K3II-收口-v25.0-2026-12-19.md)（`6378556`；585 tests）。

## 0. 一句话

在 v25 三面板+控制窗+快捷键之上，加 **4 套宿主 UI 配色主题**（origin 暗金默认 / daylight 暖纸 / nordic 冷雾 / midnight 深蓝青；`--ui-theme`、F9、控制窗按钮循环；只重着色宿主 Tk 树/Canvas 图元/ttk Notebook，body 画布保留 body 主题；PIL 示意屏与图片不变）+ **整理窗口**（工具栏/控制窗/F10，状态栏反馈）+ **自适应排布**（高屏三面板差几像素时收紧列内 gap→≥3、margin→≥2，避免无谓落入与主窗重叠的兜底）；控制窗快捷键提示缩为紧凑行，控制窗恢复 450×658；主窗 1036×1240；三主题四窗 CUA 实测无重叠。测试 585→**593**（+8）。全为宿主窗口/宿主配色；不改固件/镜像/检查点/引擎；不做图像后处理。

## 1. 交付

### 1.1 M90 UI 配色主题（`k3ii/ui/ui_theme.py` 新 + app/面板接线）
- `ORIGIN_TOKENS` 23 token；`PALETTES` 4 套（每套 23 唯一 hex；origin=恒等）；`UI_THEMES/UI_THEME_LABELS/DEFAULT_UI_THEME`；`normalize_ui_theme/palette_for/ui_theme_label/next_ui_theme/theme_color_map/remap_color`。
- Tk：`remap_widget_tree`（Tk 组件选项 + Canvas 非 image 图元 fill/outline；`_ui_theme_skip` 整棵跳过）；`apply_ttk_style`（clam；TNotebook/Tab 背景/前景/选中/active/padding）；`apply_ui_theme_tree(root, old, new)`（映射 + 根 bg + ttk）。
- TkApp：`ui_theme` 参数（默认 origin）；`_c(origin_hex)`（未初始化 fake 安全）；init 应用初始主题；`cycle_ui_theme(step)` 逐树重着色 root+各 panels.top、更新 attrs、刷新控制窗、状态栏说明；动态绘制（键/拨盘/参数标签/提示/降级文本）取 `_c`；`body_canvas._ui_theme_skip=True`。
- 面板：ControlsPanel 全量 `_c`；Float/Body chrome 用 `_c`，body canvas skip；非 origin 新建面板直接用当前主题（隐藏 smoke daylight 重建 controls 验证）。

### 1.2 M91 整理窗口 + 自适应排布 + 紧凑提示
- 工具栏 realscreen 新增 `整理窗口` 按钮（WINDOW_ORDER 三按钮后）；`arrange_windows()` 调 `arrange_panels()`，状态栏有/无面板反馈；ControlsPanel qrow1 + `整理窗口`（`_act_arrange`）、qrow2 + `界面配色：<theme>（点此切换）`（`_on_ui_theme`）。
- `arrange_panels`：总高 `sum(h)+gap*(n-1)` > `screen_h-2*margin` 时 gap 8→≥3，再 margin 4→≥2；仍不行才交给 `arrange_positions`（左侧/下方/兜底）。
- `KeyBindings.compact_hint()`（控制窗窄提示；`shortcut_hint()` 仍 11 项完整）；ControlsPanel refresh 改用 compact_hint + 短注；控制窗高度 674→658（实测）。

### 1.3 M92 快捷键/CLI/帮助
- `DEFAULT_ROWS` 9→11：`cycle_ui_theme` F9（界面配色）、`arrange_windows` F10（整理窗口）；`_run_shortcut` 两分支。
- `run_ui --ui-theme {origin,daylight,nordic,midnight}`（default origin；传 TkApp）；docstring 示例；帮助快捷键行追加 F9/F10；主窗帮助折行（高 +7，宽 +65 由新按钮）。

### 1.4 实测排布与截图
| 主题（启动） | main | float | body | controls | 关系 |
|---|---|---|---|---|---|
| origin | 33,26,1036,1240 | 1083,10,515,440 | 1083,458,658,312 | 1083,778,450,658 | main right1069→gap14；列内 gap8；bottom1436 |
| daylight | 163,156,1036,1240 | 1213,10,515,440 | 1213,458,658,312 | 1213,778,450,658 | main right1199→gap14；bottom1436 |
| midnight | 137,130,1036,1240 | 1187,10,515,440 | 1187,458,658,312 | 1187,778,450,658 | main right1173→gap14；bottom1436 |

- 截图 8 张：`docs/images/k3ii-v26-origin-main-with-windows.png`（`CDA439D9774D9A3500B83035C2015112A8309640BF83F6A9DC705F29E27C9A81`）与 `origin-controls-window.png`（`84CBA403C1865CFE80B51D9FF96090F2CE8862E145106745559C6DA78F32D386`）；`daylight-{main-with-windows,controls-window,float-window,body-window}.png`（`BD2FF4E2…4027` / `B3359FFF…9677` / `C0BEA21F…2A55` / `3A09F35B…9E98`）；`midnight-{main-with-windows,controls-window}.png`（`E0F314FE…6702` / `E2EA3D6A…923B`）。完整哈希/尺寸见报告 §2。
- 修复记录：daylight 首启控制窗 674 高 → 右列总高 1442>1432 → 回退兜底与主窗重叠（CUA 03:58：float x11/body x534/controls x1200 @y4）；加 compact_hint + 自适应 gap 后重启 daylight/origin/midnight，三主题四窗均无叠（上表）。

## 2. 验证

| 项 | 结果 | 证据 |
|---|---|---|
| collect / 源 def | **593** / **579**（v25 585/571 +8） | 本轮实测 |
| focused | **103 passed**（realscreen31 + hostparams10 + hostdials10 + window_layout9 + panels11 + keybindings5 + controls_widgets4 + controls_panel2 + matrix_keys10 + keylabels5 + ui_theme3 + ui_theme_app3） | 本轮实测 |
| 无字体 focused | **98 passed, 5 skipped** | 本轮实测 |
| 新增测试 | `test_ui_ui_theme.py` 3；`test_ui_ui_theme_app.py` 3；`test_ui_panels.py` 11（+2）；`test_ui_keybindings.py` 5 更新；`test_ui_controls_panel.py` 2 更新 | 报告 §4 |
| 隐藏 Tk smoke | `v26_theme_smoke.py` 通过：4 主题循环/新面板主题/初始 midnight/F9/F10/arrange 状态栏/body canvas 不变 | `_analysis/refs/v26_theme_smoke.py`（ignored） |
| 真窗 CUA | 三主题四窗 bounds 无重叠（上表）；8 张截图 | CUA `getWindows/getScreenshot` |
| 全量 gate（593） | **593 passed, 0 skipped, 1 warning in 521.78 s**（pytest 522.6 / verify_all 22.6 / verify_lv 12.3 / consistency 1.0）；四项 **558.5 s**；**AV 148**；wrapper **exit 0**（04:05:08–04:14:27 本机） | `_analysis/m90_gate_full_593.txt` |
| verify_evening | **exit 0 / 全部通过**（9 段 16 项 OK；最终 04:16:52 本机） | `_analysis/m90_verify_evening.txt` |
| selfcheck / demo | `--selfcheck` **exit 0、自检结果全部通过**（4 源 OK）；`run_demo.py --fast` **exit 0** | `_analysis/m90_selfcheck.txt`、`m90_demo_fast.txt` |
| 文档门禁 | doc audit 162/162/0；consistency 全部一致（最终复跑 06:1x） | 本轮实测 |
| clean-clone | HEAD `1cff3b7`：**zip 8,201,886 B；3947 = tracked 3945 + 2**；collect **593**（1.82 s）；selfcheck 全部通过（exit 0，3.5 s）；focused **103 passed**（exit 0，5.9 s）；`--fast` **38.1 s** 四项 OK（pytest SKIP，37.9 s）；demo `--fast` exit 0；副本 `F:\gfx100s-emulator\_audit_cleanclone_v26_final` | `_analysis/m90_clean_clone_v26_final.md` |

## 3. 诚实边界 / 未做

1. **宿主 UI 配色**：只改宿主 Tk 窗口颜色；PIL 示意屏/宿主镜像/机身 LCD/肩屏图元与图片文件不变；不是固件/相机 UI 配色，不写固件/检查点/镜像/引擎。
2. 4 套是自定义调色（origin/daylight/nordic/midnight），非 GFX 5 套 UI 主题复刻；系统原生按钮保留外观（不改 bg），ttk 仅 Notebook/Tab 使用 clam 定制；Windows 当前 DPI/字体实测，未穷举其它。
3. Body 三面画布保留 body 主题（dark/studio）不随 UI 主题；机身窗 chrome/文字随 UI 主题。UI 主题不持久化（重启回 `--ui-theme`/origin）；F9/F10 为焦点快捷键非全局；不向固件发键。
4. 整理窗口不持久化位置；自适应 gap≥3/margin≥2；bottom1436 紧贴 1440，任务栏可能遮 4px；更小屏仍走左/下/兜底，不保证任意 DPI/任务栏场景不遮挡。
5. 未做图像后处理/光学/音频/六面/贴图/语言；未改引擎/镜像；未重跑 soak。

## 4. 文件地图

- 代码：`k3ii/ui/ui_theme.py`（新）、`k3ii/ui/app.py`、`k3ii/ui/keybindings.py`、`k3ii/ui/controls_panel.py`、`k3ii/ui/panels.py`、`k3ii/ui/realscreen.py`、`run_ui.py`。
- 测试：`tests/test_ui_ui_theme.py`（新）、`tests/test_ui_ui_theme_app.py`（新）、`tests/test_ui_keybindings.py`、`tests/test_ui_panels.py`、`tests/test_ui_controls_panel.py`。
- 报告/截图：`_analysis/m90_m92_v26_ui_theme.md`；`docs/images/k3ii-v26-{origin,daylight,midnight}-*.png`（8 张）；日志 `m90_gate_full_593*.txt`、`m90_verify_evening.txt`、`m90_selfcheck.txt`、`m90_demo_fast.txt`、`m90_clean_clone_v26_final.*`。
- 文档：本文件、`docs/PENTAX-K3II-当前入口-v26.0-2026-12-19.md`、推进记录/计划 §9、README/审计。
