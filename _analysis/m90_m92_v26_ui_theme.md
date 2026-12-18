# m90–m92 · v26.0 GFX 对标窗口显示：宿主 UI 配色主题（4 套）+ 整理窗口/自适应排布 + F9/F10

> 日期：2026-12-19 凌晨场（03:57–04:0x，Asia/Shanghai）；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`；基线 v25.0 `6378556`/`4735e7d`（585 tests）。
> 仍只做**宿主窗口显示/交互**：不碰图像后处理、光学、音频、六面/贴图、固件/镜像/检查点/引擎；PIL 示意屏像素不变。

## 0. 一句话

新增 **4 套宿主 UI 配色主题**（origin 暗金默认 / daylight 暖纸浅色 / nordic 冷雾浅色 / midnight 深蓝青）：`--ui-theme` 启动选择，主窗/面板焦点按 **F9** 或控制窗 `界面配色：…` 按钮在运行中循环切换；只重着色宿主 Tk 组件树/Canvas 图元（含 23 个颜色 token 的旧→新映射 + ttk Notebook/Tab 样式），**PIL 示意屏/宿主镜像像素与固件不变**。新增 **整理窗口**（工具栏按钮 / 控制窗按钮 / **F10**：按主窗+屏幕重排已开面板并状态栏反馈）；`arrange_panels` 对高屏 3 面板加入**自适应收紧列内 gap/margin**（防止差几像素就落入与主窗重叠的兜底），控制窗快捷键提示改紧凑行（11 项仍全在完整表/hint 中）使 11 项时高度保持 658、不再撑高。主窗工具栏 +`整理窗口`，主窗实测 **1036×1240**；四窗在 origin/daylight/midnight 三套主题下均 CUA 实测无重叠。测试 585→**593**（+8：theme 3 + theme app 3 + adaptive arrange 2）。

## 1. 实现

### 1.1 `k3ii/ui/ui_theme.py`（新；纯数据/纯映射 + Tk 遍历重着色）
- `ORIGIN_TOKENS` 23 个语义 token（bg/canvas_deep/dial_bg/ink/dial_inner/dial_hub/raised/edge/edge2/line/muted/hint/dim/soft/status/fg_soft/shoulder/fg/help/ink_soft/warn/accent/fg_hi），hex 均唯一；`PALETTES` = origin/daylight/nordic/midnight，每套 23 token 齐且 hex 唯一；origin 恒等。
- 纯函数：`normalize_ui_theme`（strip/lower；未知 ValueError）；`palette_for`（副本）；`ui_theme_label`；`next_ui_theme(current,step)` 环绕；`theme_color_map(old,new)`（旧主题 hex→新主题 hex）；`remap_color`（大小写不敏感、非字符串/未知原样）。
- Tk 遍历：`remap_widget_tree(widget, mapping)` 递归修改 Tk 选项（bg/fg/activebackground/activeforeground/highlight*/disabled*/select*/insertbackground 中可读到的）；对 `tk.Canvas` 额外映射每个非 image 图元的 `fill`/`outline`（不碰 PhotoImage）；`_ui_theme_skip=True` 的组件整棵跳过（body 矢量画布保留 body 主题 dark/studio）。返回修改计数。
- `apply_ttk_style(root, theme)`：切到 `clam`（可用时）并配置 TNotebook/TNotebook.Tab（背景=bg/raised，选中=accent/ink，active=edge/fg_hi，padding 7×3）。`apply_ui_theme_tree(root, old, new, ttk_style=True)`：重着色 + 根 bg=新主题 bg + ttk 样式。

### 1.2 TkApp 接线（`app.py`）
- `TkApp(..., ui_theme=DEFAULT_UI_THEME)` 新关键字参数（默认 origin；旧调用不变）；init 早段 `ui_theme=normalize_ui_theme`、`ui_palette=palette_for`、`_ui_theme_map=theme_color_map(origin, current)`；`background=self._c(background)`；`_c(origin_hex)` 查表（未初始化 fake 安全返回原 hex）。
- init `_build(background)` 后 `apply_ui_theme_tree(self.root, origin, current)`：初始 non-origin 直接得到目标主题；origin=恒等色 + ttk 样式。
- 动态重绘改成取色：`_draw_keys`、`_draw_dial_knob`、`_refresh_param_labels`、`_refresh_dial_labels`（两处 changed fg）、`_draw_screen_hint`、`_on_capture` 文本降级行的 `fill`/`fg`/`outline` 用 `self._c(...)`；静态构建组件由初始/切换遍历重着色；`body_canvas._ui_theme_skip=True`。
- `cycle_ui_theme(step=1)`：`next_ui_theme`（步进为 0/4 倍数时不变直接返回）→ 对 root 与每个有 `top` 的面板 `apply_ui_theme_tree(old,new)` → 更新 `ui_theme/ui_palette/_ui_theme_map/_bg` → `_refresh_controls_panel()` → 状态栏『宿主 UI 配色：<label>（只换宿主窗口配色；不改示意屏像素/固件）』，sticky 2.5；返回新主题名。
- `arrange_windows()`：`arrange_panels()`；有面板→状态栏『已整理窗口：N 个宿主面板按主窗/屏幕重排（不写固件/不持久化）』；无面板→『整理窗口：当前没有已开面板（先开浮动屏幕/机身窗/控制窗）』；返回 pos。工具栏 realscreen 新增 `整理窗口` 按钮（WINDOW_ORDER 三按钮之后）；主窗宽 971→**1036**、高 1233→**1240**（帮助新增 F9/F10 行折行）。
- `_run_shortcut`：加 `cycle_ui_theme`（`cycle_ui_theme(1)`）与 `arrange_windows`（`arrange_windows()`）。

### 1.3 面板适配
- `ControlsPanel`：全部彩色字面量改 `self._c("#…")`（23 处映射；无 app._c 的 fake 安全）；`refresh()` 用 `_c` 重设焦点按钮（active 金/默认 raised；activebackground 等）与拨盘描边/填充/文字；新增 `界面配色：<theme>（点此切换）` 按钮（qrow2）+ `整理窗口` 按钮（qrow1）；`_on_ui_theme`→app.cycle_ui_theme(1)，`_act_arrange`→app.arrange_windows()；无对应 app 方法时状态栏说明/返回 False；`destroy` 清按钮引用。
- `ControlsPanel.refresh` 快捷键提示改用 `KeyBindings.compact_hint()`（`快捷键（宿主）：F5 抓帧 · F6 浮屏 · F7 机身 · F8 控制 · [ ] 前拨轮 · , . 后拨轮 · Ctrl+R 恢复 · F9 配色 · F10 整理`）+ `\n（主窗/面板有焦点时；只驱动宿主功能）`；完整 `shortcut_hint()` 仍 11 项全称（测试保留）。控制窗实测 450×658（之前 452×674 因提示多折一行）。
- `FloatMonitorPanel`/`BodyPanel`：chrome bg/fg/canvas bg/warn 文案取色用 `_c`；Body 画布 `_ui_theme_skip=True`（body dark/studio 不受 UI 主题影响；顶栏/说明/按钮仍随 UI 主题 bg/fg 重着色）。
- 非 origin 下新建的面板直接用当前 `_c` 颜色（隐藏 smoke：daylight 下重建 controls → bg #f2ede2、summary #bf4e12、dialbg #fbf7ee、focus #bf4e12）。

### 1.4 键盘/CLI/帮助
- `keybindings.DEFAULT_ROWS` 9→**11**：新增 `cycle_ui_theme`（F9，标签界面配色）、`arrange_windows`（F10，标签整理窗口）；`compact_hint()` 新方法；模块 doc 更新。
- `run_ui.py`：新 `--ui-theme {origin,daylight,nordic,midnight}`（default origin）+ docstring 示例；TkApp 传 `ui_theme=getattr(args,"ui_theme","origin")`；`--controls-window` 等保持。
- `REALSCREEN_KEY_LEGEND` 快捷键行追加 `· F9 界面配色 · F10 整理窗口`（主窗帮助折为 2 行，高 +7）。

### 1.5 排布自适应（v26 修）
- 发现：F9/F10 提示让控制窗 658→674；主窗 1036×1240 @(345,193) 时右列总高 440+8+312+8+674=1442 > 1440-8=1432，`arrange_positions` 回退到左上兜底，float/body/controls @x11/534/1200 y4 与主窗重叠（CUA 03:58 实测）。
- 两道修：① 控制窗 `compact_hint` → 高回 658（总高 1426 ≤ 1432，gap8/margin4 直接右列）；② `arrange_panels` 自适应：列总高 `sum(h)+gap*(n-1)` 若 > `sh-2*margin`，先把 gap 从 8 逐降到 ≥3（每步总高减 n-1），再把 margin 从 4 降到 ≥2；仍不行才走 `arrange_positions` 左侧/下方/兜底。纯 `arrange_positions` 默认 gap=12/margin=8 行为/测试不变。
- 测试新增：三面板 440/312/674 高时 gap 8→3、x=1096、y=4/447/762、bottom 1436≤1440、`overlapping_pairs==[]`；fit 时保持 gap8/margin4 且从 anchor_y 234 起被 clamp 到 y=220（列高 1216）。

## 2. 真实窗口 CUA（三主题均四窗）

| 主题启动 | main (x,y,w,h) | float (x,y,w,h) | body (x,y,w,h) | controls (x,y,w,h) | 关系 |
|---|---|---|---|---|---|
| origin（默认） | 33,26,1036,1240 | 1083,10,515,440 | 1083,458,658,312 | 1083,778,450,658 | main right1069→x1083 gap14；列内 gap8；bottom1436 |
| daylight | 163,156,1036,1240 | 1213,10,515,440 | 1213,458,658,312 | 1213,778,450,658 | main right1199→gap14；bottom1436 |
| midnight | 137,130,1036,1240 | 1187,10,515,440 | 1187,458,658,312 | 1187,778,450,658 | main right1173→gap14；bottom1436 |

（origin 为修复后再次重启的真实窗口；daylight/midnight 也在修复后重启。三主题四窗在屏、无重叠；main bottom ≤ 1433；controls bottom 1436≤1440。绑 body 画布保留 body 主题，其他 chrome/文字/Canvas 随 UI 主题。）

### 截图（`docs/images/`）
- `k3ii-v26-origin-main-with-windows.png`（1036×1240，sha256 `CDA439D9774D9A3500B83035C2015112A8309640BF83F6A9DC705F29E27C9A81`）；`k3ii-v26-origin-controls-window.png`（450×658，`84CBA403C1865CFE80B51D9FF96090F2CE8862E145106745559C6DA78F32D386`）。
- `k3ii-v26-daylight-main-with-windows.png`（1036×1240，`BD2FF4E26DE2BE9AA472981094FC651BCC5389241FB02B4AED9A78679C124027`）；`k3ii-v26-daylight-controls-window.png`（450×658，`B3359FFFDF8757BA4BB61F5795F76AF4CD837A66E9298064DAB7EF7197629677`）；`k3ii-v26-daylight-float-window.png`（515×440，`C0BEA21FEFDD318CF752855400E84E5E4A6A59F57E8F95728CE261AB34ED2A55`）；`k3ii-v26-daylight-body-window.png`（658×312，`3A09F35B4002A87850B1C1158F46838F4A028FCFDECF4CD4F1FA8DB238E49E98`）。
- `k3ii-v26-midnight-main-with-windows.png`（1036×1240，`E0F314FE5B182406CFD1BFEC69106E6D6E910FC5938C4F9B5EB6E193F2966702`）；`k3ii-v26-midnight-controls-window.png`（450×658，`E2EA3D6AA924A8D3F083271043C385954E9CA808630071796DD13ED849BB923B`）。
- 截图是 CUA 只读捕获；本轮未发系统鼠标/键盘真实输入（主题/切换路径由隐藏 Tk smoke 的实际 Tk 回调/`_on_keypress` 验证）。

## 3.5 全量验证（提交前）

- **593 passed, 0 skipped, 1 warning in 521.78 s**（pytest 522.6 / verify_all 22.6 / verify_lv 12.3 / consistency 1.0）；四项 **558.5 s**；AV 噪声 148 行；wrapper **exit 0**（04:05:08–04:14:27）→ `_analysis/m90_gate_full_593.txt`。
- collect 593 / 源 def 579；focused **103 passed**；无字体 **98 passed, 5 skipped**；doc audit 162/162/0；consistency 一致。
- verify_evening/selfcheck/demo/clean-clone 见 `PENTAX-K3II-收口-v26.0-2026-12-19.md` 与推进记录。

## 3. 隐藏 Tk smoke（`_analysis/refs/v26_theme_smoke.py`）
- 初始 origin：root #141414、help/accent #ffd27f、key #262626、dial outline #555555、screencv #000000、controls summary #ffd27f、dialbg #101010/dialring #333333、focus #ffd27f、float canvas #000000/cap #cfcfcf、body canvas #141414/cap #cfcfcf；controls 按钮文本 `界面配色：origin（点此切换）`。
- cycle origin→daylight→nordic→midnight→origin：root/help/status/key/dial/screencv/controls top/summary/dialbg/dialring/focus/btn/float top/canvas/cap/body top/cap 全部按映射切换并回原；body canvas 始终保持 body theme #141414。
- `_on_keypress` F9 两次→daylight→nordic；状态栏『宿主 UI 配色：nordic 冷雾浅色（只换宿主窗口配色；不改示意屏像素/固件）』；`arrange_windows()` 返回 body/controls/float，状态栏『已整理窗口：3 个宿主面板按主窗/屏幕重排（不写固件/不持久化）』。
- 非 origin 新建 controls：daylight 下 bg #f2ede2 / summary accent #bf4e12 / dialbg #fbf7ee / focus #bf4e12，按钮文本 daylight；新建 TkApp `ui_theme='midnight'` 初始 root #0b1220、help #5bc8e8、key0 fill #142238。

## 4. 测试

| 文件 | 数量 | 内容 |
|---|---|---|
| `tests/test_ui_ui_theme.py`（新） | 3 | 主题目录/palette 23 唯一/非 origin 全变/origin 恒等/副本；normalize/next 环绕/标签/非法；颜色映射双向/跨主题/大小写/非字符串/全主题对完整。 |
| `tests/test_ui_ui_theme_app.py`（新） | 3 | `_c` 查表/未知/未初始化；`cycle_ui_theme` fake root+panels（origin→daylight→nordic→midnight→origin、旧→新参数、跳过 None top、状态栏/refresh、步进 0/4/5）；catalog 一致性。 |
| `tests/test_ui_keybindings.py`（5 tests，更新） | 5 | 默认 11 行/F9/F10/action_for/未修饰；compact_hint 令牌；TkApp F9/F10 分发（stub）；reset/hint。 |
| `tests/test_ui_panels.py` | 11（+2） | run_ui `--ui-theme`/daylight/nordic/midnight/透传断言；自适应 gap（tall 三面板→gap3/x1096/y4,447,762/bottom1436/overlap空）；fit 时保持 gap8/margin4 且 y clamp 220。 |
| `tests/test_ui_controls_panel.py` | 2（更新） | fake app 加 cycle_ui_theme/arrange_windows；`_act_arrange`/`_on_ui_theme` 走 app；无能力 app 安全 False+状态；`ui_theme_btn=None`。 |
| `tests/test_ui_controls_widgets.py` | 4（未变） | 纯几何/摘要。 |
| 既有 UI/全部 | 585→**593** | +8；collect 593，源 def **579**；focused **103 passed**；无字体 **98 passed, 5 skipped**。 |

## 5. 诚实边界

- UI 主题只改**宿主 Tk 窗口颜色**；PIL 示意屏/浮动镜像/机身 LCD/肩屏图元像素与图片文件**不变**（`--ui-theme` 不改 `frame_realscreen.png`/render_* 哈希）；不是固件/相机 UI 配色，不写固件/检查点/镜像/引擎。
- 4 套是自定义宿主配色（origin/daylight/nordic/midnight），非 GFX 主题复刻；按钮保留系统原生外观；ttk 仅 Notebook/Tab 用 clam 样式；Windows 当前 DPI/字体实测，未穷举其它布局/DPI。
- Body 画布（三面机体 dark/studio）**不随 UI 主题**重着色（保持「身体主题」独立），只有机身窗 chrome/文字随 UI 主题；这是设计边界，不是 body 主题被替换。
- UI 主题运行期不持久化（每次启动 `--ui-theme` 或 F9；关闭重开回 CLI/默认 origin）；`F9/F10` 与主窗/面板焦点绑定，非全局热键、不向固件发键。
- 整理窗口不持久化位置；点击/运行后按主窗+屏幕重算；自适应 gap 下限 3/margin 下限 2；更小屏仍可能走左侧/下方/兜底（纯 arrange fallback），不保证任意 DPI/任务栏遮挡（bottom 1436 紧贴 1440，任务栏可能遮 4px）。
- 无图像后处理/光学/音频/六面/贴图；未改引擎/镜像；未重跑 soak。

## 6. 文件地图

- 新：`k3ii/ui/ui_theme.py`、`tests/test_ui_ui_theme.py`、`tests/test_ui_ui_theme_app.py`；改：`k3ii/ui/app.py`、`k3ii/ui/keybindings.py`、`k3ii/ui/controls_panel.py`、`k3ii/ui/panels.py`、`k3ii/ui/realscreen.py`、`run_ui.py`、`tests/test_ui_keybindings.py`、`tests/test_ui_panels.py`、`tests/test_ui_controls_panel.py`。
- 截图 8 张 `docs/images/k3ii-v26-*.png`；日志 `m87...` 为 v25；本轮 v26 gate/log 见 `m90_*`；报告本文件；入口/收口/推进/README/审计随后落盘。
