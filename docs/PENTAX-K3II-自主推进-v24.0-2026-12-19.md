# PENTAX K-3 II 模拟器 · 自主推进记录 v24.0（2026-12-19 凌晨→11:30 · 对标 GFX 的窗口显示功能）

> 触发：用户 2026-12-19 02:23 指令（『根据方案继续推进…当前阶段性目标=对标GFX的窗口显示功能单独功能，不做图片后处理等复杂流程…准确获取本机时间，持续到11:30，不要早停』）；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`（rev3 armed；objective=v23 收口 + v24+ 窗口显示至 11:30）。
> 计划：[自主长程计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)；v23：[收口 v23.0](PENTAX-K3II-收口-v23.0-2026-12-19.md)（代码 `aeb9b14`；clean-clone 报告提交 `21776c3`）。
> 所有时刻为本机 `Get-Date` 实际输出（Asia/Shanghai）；本文件持续追加，直到 11:30 收尾。

## 阶段 1：v24.0 独立窗口显示基础（02:50–03:0x）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 02:50:24 | v23 收口完成（HEAD `21776c3`，clean）；读取时间；开始 v24.0 | `Get-Date`；git log |
| 02:50–02:53 | 设计并写 `k3ii/ui/window_layout.py`（纯逻辑 open/pin/scale + `arrange_positions` 右列/左列/下方/兜底 + `overlapping_pairs`）；`tests/test_ui_window_layout.py`（9 tests，先红后修：上移 clamp 期望、防压主窗拒绝）→ 9 passed | 本轮实测 |
| 02:53–02:57 | `k3ii/ui/panels.py` `float_caption` + `FloatMonitorPanel`（Toplevel/Canvas、1×/2× zoom、Pin topmost、抓一帧、隐藏可重开、跟随帧/caption）；`app.py` 面板管理（window_layout/_panels/open/close/toggle/arrange/_on_capture/_on_root_configure 防抖/close destroy）；工具栏 +`浮动屏幕`；`run_ui --float-monitor`；`tests/test_ui_panels.py`；隐藏 Tk smoke 通过 | `v24_float_smoke.py`（refs） |
| 02:54–02:57 | 真窗两窗（--float-monitor）CUA 截图与 `getWindows`：初始 float x=1077 与主窗外框重叠约 55px（Tk req 宽 798 比外框 865 小）；加 `<Configure>` 防抖重排 + 延迟 350ms 重排后修复：main x85 w865 → float x895?（二次改后）；随后 padding 修复 | CUA窗口bounds；隐藏 smoke |
| 02:58–03:02 | **M86** `panels.body_window_caption` + `BodyPanel`（三面 `compose_parts` 640×210 / 49 图元、`back.lcd`+`back.eyecup` 镜像、`top.lcd` 肩屏、dark/studio 主题、点击 `hit_parts`→`key_for_body_part` 仅 back.menu/back.af/front.release、130ms 按压反馈）；app `_ensure_panel('body')`、工具栏 +`机身窗`、`_update_panels_state`（_on_state/_fire_shutter）、run_ui `--body-window`；`v24_body_smoke.py` 通过（按钮 invoke/主题/点击/重开/destroy） | 本轮实测 |
| 03:00–03:03 | 修正面板 `size_hint` 计 Tk 标题栏/边框余量（+12×40）→ 三窗 CUA bounds：main 918×1199 @ (59,52) → right 977；float 515×440 @ (995,83)（gap 18，底 523）；body 658×312 @ (995,543)（gap 20）→ 无重叠；保存截图 `docs/images/k3ii-v24-main-with-float.png`（`DEB26832…`）、`k3ii-v24-float-monitor.png`（`EEB5C780…`）、`k3ii-v24-body-window.png`（`7954613A…`） | CUA getWindows/getScreenshot |
| 03:03–03:04 | 新增单测：window_layout 9 + panels 9（含 fake root after 防抖、多面板排布、body 路由、update_state）；collect **572**（源 def 558）；focused **82 passed**；无字体子集（hostparams/hostdials/window_layout/panels）36 passed；报告 `_analysis/m84_m86_window_display.md` | 本轮实测 |
| 03:04–03:06 | 文档：`m84_m86_window_display.md`、入口 v24.0、推进记录、README 572/558、doc audit 162/162/0、consistency 一致 | 本轮实测 |
| 03:06:25–03:13:27 | **全量 gate（572）** 后台 job `pwsh-45a782955c414c75`（exit 0）→ `_analysis/m84_gate_full_572.txt`：**572 passed, 0 skipped, 1 warning in 386.54 s**（pytest 387.2 / verify_all 21.8 / verify_lv 11.6 / consistency 0.7）；四项 **421.3 s**；**AV 148** | `m84_gate_full_572.txt` |
| 03:13–03:16 | **verify_evening exit 0、全部通过**（9 段 16 项 OK）；`run_ui --selfcheck` exit 0（自检结果全部通过）；`run_demo --fast` exit 0；日志 `m84_verify_evening.txt`/`m84_selfcheck.txt`/`m84_demo_fast.txt` | 本轮实测 |
| 03:16–03:17 | doc audit 162/162/0；consistency 一致（v24 入口/README=572）；WIP v25 临时移出到 `_analysis/refs/wip_v25`；提交 v24.0 = **`2872bac`**（16 files changed, 1628 insertions） | git log |
| 03:17–03:18 | **v24 clean-clone**（HEAD 2872bac）：zip 7,310,620 B；**3918 = tracked 3916 + 2**；collect 572；selfcheck OK；focused **82 passed**（5.7 s）；`--fast` 40.0 s 四项 OK；demo exit0；日志 `m84_clean_clone_v24_final.txt` | `m84_clean_clone_v24_final.md` |
| 03:19 | 提交 v24 clean-clone 报告/填数 = `08622d3`；恢复 v25 WIP（`keybindings.py`/`controls_widgets.py`/`controls_panel.py` 及其测试从 `refs/wip_v25` 移回） | git log；status |

## 阶段 2：v25.0 控制窗 + 宿主快捷键（03:19–03:3x）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 03:19–03:24 | 实现 v25：`HostParams.set_value` / `RealStatusSource.set_host_param` / `TkApp._set_param_value`（模式钩子保留）；`controls_panel.ControlsPanel`（摘要、8 模式拨盘、3 对焦按钮、快捷操作、快捷键提示、边界）；`controls_widgets.py` 纯几何/选项；`keybindings.py`（9 动作 F5–F8、`[ ]`、`, .`、Ctrl+R；bind/reset/chord/hint）+ TkApp `_on_keypress/_run_shortcut`（仅 realscreen root+三面板 Toplevel 绑定）；帮助行、`run_ui --controls-window`、工具栏第 3 按钮 | 本轮实测 |
| 03:21–03:23 | 三面板+主窗排布偏差：v24 `size_hint` req+12×40 使三面板右列总高超过 1440 余量 → 落入兜底重叠；改 **req+2×32**（CUA 外框实测）且 app `gap=8, margin=4` → 04 面板可右排 | CUA getWindows |
| 03:23–03:26 | 隐藏 smoke `v25_controls_smoke.py`：F6/F7/F8 开三面板；TAv 点击/滚轮 TAv→M→B/圆心不改；MF.AF.C `.invoke()`；`]`,`,`,`.`,F5,Ctrl+R；F8 开合；WM close/destroy 全通过 | refs smoke |
| 03:25–03:26 | 真窗重启（4 窗）：CUA bounds main (33,26,971,1233)、float (1018,10,515,440)、body (1018,458,658,312)、controls (1018,778,452,658)；无重叠，bottom 1436；控制窗标题修短不截断；截图 `docs/images/k3ii-v25-*.png`（main `AB17D1DA…`、float `34ABE1FC…`、body `7954613A…`、controls `29A07FBF…`） | CUA |
| 03:26–03:29 | 测试：hostparams +2（10）；keybindings 5；controls_widgets 4；controls_panel 2；panels 调整；collect **585**（源 def 571）；focused **95 passed**；无字体 **90 passed, 5 skipped**；报告 `m87_m89_v25_controls_shortcuts.md`、入口/收口 v25.0 | 本轮实测 |
| 03:29–03:31 | 文档：报告 `m87_m89_v25_controls_shortcuts.md`、入口 v25.0、收口 v25.0、README（585/571）、审计 item15；consistency 全部一致（585/571）+ doc audit 162/162/0 | 本轮实测 |
| 03:31:41–03:39:57 | **全量 gate（585）**（job `pwsh-1704b798b84e418c`，exit 0）→ `_analysis/m87_gate_full_585.txt`：**585 passed, 0 skipped, 1 warning in 457.51 s**（pytest 458.3 / verify_all 23.3 / verify_lv 13.2 / consistency 1.5）；四项 **496.3 s**；**AV 148** | `m87_gate_full_585.txt` |
| 03:40–03:43 | **verify_evening exit 0、全部通过**（9 段 16 项 OK）；`--selfcheck` exit 0（自检结果全部通过）；`run_demo --fast` exit 0；日志 `m87_verify_evening.txt`/`m87_selfcheck.txt`/`m87_demo_fast.txt` | 本轮实测 |
| 03:43 | 提交 v25.0 代码+文档+截图 = **`6378556`**（24 files changed, 1221 insertions(+), 28 deletions(-)；tracked 3930） | git log |
| 03:43–03:53 | 无并发干净重跑全量 gate（wrapper job `pwsh-bf72e8fa72a541e9`，exit 0，log `m87_gate_full_585b.txt`，UTF-8）：**585 passed, 0 skipped, 1 warning in 554.04 s**（pytest 554.9 / verify_all 31.7 / verify_lv 15.8 / consistency 1.7）；四项 **604.1 s**；AV 148；wrapper 03:53:49 结束（较首跑慢因同时做 v26 预备，不改变通过事实） | `m87_gate_full_585b.txt` |
| 03:55–03:56 | **v25 clean-clone**（HEAD 6378556）：zip 7,581,070 B；**3932 = tracked 3930 + 2**；collect **585**；selfcheck 全部通过（3.8 s）；focused **95 passed**（9.4 s）；`--fast` **48.4 s**（四项 48.2 s；verify_all 30.7/verify_lv 16.6/consistency 0.9）；demo exit0（15.7 s）；日志 `m87_clean_clone_v25_final.txt`，报告 `m87_clean_clone_v25_final.md` | 本轮实测 |
| 03:56–03:57 | 提交 v25 clean-clone 报告/填数 = **`4735e7d`**；v26 WIP 继续暂存 `refs/wip_v26` | git log |

## 阶段 3：v26.0 宿主 UI 配色主题 + 整理窗口/自适应排布（03:57–04:0x）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 03:44–03:57 | 在 clean gate 运行期间于 `_analysis/refs/wip_v26/` 离线完成 v26 草稿：`ui_theme.py`（23 token × 4 主题，旧→新映射，Tk 树/Canvas/ttk 重着色）、app `_c/ui_theme/cycle_ui_theme/arrange_windows`、F9/F10、`--ui-theme`、ControlsPanel 配色按钮/整理按钮/紧凑提示、panels body canvas skip、测试草稿（theme 3+3、keybindings 更新、panels 自适应+2） | staging（ignored） |
| 03:57–03:58 | 拷入 repo 跑 focused：先 101、修 `_c` 未初始化 fake 安全 + next(6) 测试期望 → 101 passed；隐藏 smoke `v26_theme_smoke.py` 通过（4 主题色值/回环/F9/F10/新面板/初始 midnight/body canvas 不变） | 本轮实测 |
| 03:58–03:59 | 真窗 daylight 首启：主窗 1036×1240、控制窗 452×674（11 项全称提示多折一行）→ 右列总高 1442>1432 → 兜底散落左上（float x11/body x534/controls x1200 y4 与主窗重叠）；确定紧凑提示 + 排布自适应方案 | CUA getWindows |
| 03:59–04:00 | 修：`KeyBindings.compact_hint`（控制窗用紧凑行，高 674→658）；`arrange_panels` 列内 gap 8→≥3/margin4→≥2 自适应；加 tests（tall 三面板 gap3 x1096 y4/447/762 bottom1436；fit y clamp 220）；focused 103 passed。重启 daylight：四窗 main(163,156,1036,1240)、float(1213,10,515,440)、body(1213,458,658,312)、controls(1213,778,450,658) → 无叠；截图 4 张 | CUA；本轮实测 |
| 04:00–04:01 | 真窗 midnight 启动（main 137,130,1036,1240；x1187 列；无叠），截图 2 张；真窗 origin 默认启动（main 33,26,1036,1240；x1083 列；无叠），截图 2 张 → 共 8 张 `docs/images/k3ii-v26-*.png`；关闭窗口清 debug.log | CUA |
| 04:01–04:03 | collect **593**（源 def 579）；focused **103 passed**；无字体 **98 passed, 5 skipped**；隐藏 smoke 通过；报告 `m90_m92_v26_ui_theme.md`、入口/收口 v26.0 写入 | 本轮实测 |
| 04:03–04:05 | README（593/579）、审计 item16、计划 §9、报告/入口/收口；doc audit 162/162/0；consistency 一致（593/579） | 本轮实测 |
| 04:05:08–04:14:27 | **全量 gate（593）**（wrapper job `pwsh-d85d10a905134131`，exit 0）→ `_analysis/m90_gate_full_593.txt`：**593 passed, 0 skipped, 1 warning in 521.78 s**（pytest 522.6 / verify_all 22.6 / verify_lv 12.3 / consistency 1.0）；四项 **558.5 s**；**AV 148** | `m90_gate_full_593.txt` |
| 04:14–04:17 | **verify_evening exit 0、全部通过**（9 段 16 项 OK）；`--selfcheck` exit 0（自检结果全部通过）；`run_demo --fast` exit 0；日志 `m90_verify_evening.txt`/`m90_selfcheck.txt`/`m90_demo_fast.txt` | 本轮实测 |
| 04:17 | 提交 v26.0 = **`1cff3b7`**（27 files changed, 832 insertions(+), 54 deletions(-)；tracked 3945） | git log |
| 04:18–04:19 | **v26 clean-clone**（HEAD 1cff3b7）：zip 8,201,886 B；**3947 = tracked 3945 + 2**；collect **593**（1.82 s）；selfcheck 全部通过（3.5 s）；focused **103 passed**（5.9 s）；`--fast` **38.1 s**（四项 37.9 s；verify_all 23.3/verify_lv 13.4/consistency 1.3）；demo exit0（14.1 s）；日志 `m90_clean_clone_v26_final.txt` | 本轮实测 |
| 04:18–04:20 | 并行开始 **v27.0 Control Panel 宿主联动**：拷入 staged `realscreen.py/hostparams.py/test_ui_panel_hostsync.py`；targeted 44 passed；4 张动态 panel PNG 生成并目视通过（A: HDR1/AF.C/RAW+；LV: HDR2/RAW+；C: TAv/Shutter & Aperture Priority/HDR 3；C M/Manual Exposure；文字不溢出）；隐藏 Tk smoke `v27_panel_smoke.py` 通过（app 抓帧→PNG→caption_label 更新/bytes 相等/reset 回默认）；提交 v26 clean 报告后继续 v27 文档/全量验证 | 本轮实测 |

## 阶段 4：v27.0 Control Panel 宿主联动（04:18–04:2x）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 04:18–04:20 | 实现/合入：`HostParams.PANEL_HOST_KEYS/panel_overrides`；`render_panel/LV/C(values=None)` changed-only 覆盖 #9 HDR(filter)/#16 focus(A)/#19 format(A·LV)/C #23 模式字母+#2 模式全名(exposure_mode)；`panel_host_fields/panel_host_caption`；RealStatusSource `_render('panel')` 传 overrides、更新 caption、info 加 `panel_host_overrides`/`panel_host_fields`；新增 `tests/test_ui_panel_hostsync.py` 3 tests；既有 panel hash/金标全过 | 本轮实测 |
| 04:20–04:21 | 4 张动态 PNG 生成（`v27_panel_demo.py`→`docs/images/k3ii-v27-*.png`）并目视：A AF.C/RAW+/HDR 1、LV RAW+/HDR 2、C TAv/Shutter & Aperture Priority/HDR 3、C M/Manual Exposure；隐藏 smoke `v27_panel_smoke.py` 通过（含修正 C 预期：filter HDR 1 在 C 也映射 → 初次切 C 应显示 HDR 1；final 全 True） | 本轮实测 |
| 04:21–04:22 | 测试：collect **596**（源 def 582）；focused **106 passed**；无字体 **101 passed, 5 skipped**；报告 `m93_v27_panel_hostsync.md`、入口/收口 v27.0 写入 | 本轮实测 |
| 04:22–04:24 | README（596/582）、审计 item17、计划 §9、报告/入口/收口 v27；doc audit 162/162/0；consistency 全部一致 | 本轮实测 |
| 04:22:08–04:29:35 | **全量 gate（596）**（job `pwsh-64a7fe7fb2c54b52`，wrapper exit 0）→ `_analysis/m93_gate_full_596.txt`：**596 passed, 0 skipped, 1 warning in 410.37 s**（pytest 411.2 / verify_all 22.7 / verify_lv 12.3 / consistency 1.1）；四项 **447.3 s**；**AV 148** | `m93_gate_full_596.txt` |
| 04:29–04:32 | **verify_evening exit 0、全部通过**（9 段 16 项 OK）；`--selfcheck` exit 0（全部通过）；`run_demo --fast` exit 0；日志 `m93_verify_evening.txt`/`m93_selfcheck.txt`/`m93_demo_fast.txt` | 本轮实测 |
| 04:32 | 提交 v27.0 = **`5d9cbcc`**（14 files changed, 412 insertions(+), 21 deletions(-)；tracked 3954） | git log |
| 04:33–04:34 | **v27 clean-clone**（HEAD 5d9cbcc）：zip 8,291,249 B；初始 **3956 = tracked 3954 + 2**；collect **596**（1.83 s）；selfcheck 全部通过（3.5 s）；focused **106 passed**（6.4 s）；`--fast` **40.0 s**（四项 39.8 s；verify_all 24.0/verify_lv 14.9/consistency 0.9）；demo exit0（13.6 s） | `m93_clean_clone_v27_final.txt` |
| 04:33–04:34 | 并行合入 **v28.0 宿主窗口偏好**：拷入 `ui_prefs.py`（新）+ app/panels/run_ui + tests 2 个（+7）；prefs 相关 28 tests passed；隐藏 Tk smoke `v28_prefs_smoke.py` 通过（保存→重启恢复 daylight/studio/三面板/Pin/2×/960×640/body canvas studio；坏 JSON 安全默认+警告+状态栏）；真窗 `--prefs-file` 恢复 daylight+studio+四窗 CUA 截图 3 张；关闭窗口 | 本轮实测 |
| 04:34 | 提交 v27 clean-clone 报告/填数 = **`c563f8b`** | git log |

## 阶段 5：v28.0 宿主窗口偏好持久化（04:33–04:4x）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 04:23–04:34 | 离线 staging `wip_v28/ui_prefs.py`（schema/校验/原子读写）、app/panels/run_ui 补丁与 tests 2 个；v27 gate/clone 期间完成 | staging（ignored） |
| 04:35–04:36 | 拷入 repo；prefs 相关 28 tests passed；隐藏 Tk smoke `v28_prefs_smoke.py` 通过（保存逐项落盘→重启恢复 daylight/studio/三面板/Pin/2×/960×640/body studio；坏 JSON 默认+警告）；真窗 `run_ui --realscreen --prefs-file _analysis/refs/v28_prefs_demo.json`（无其他 flags）恢复四窗：main(215,193,1036,1240)、float(1265,10,515,440)、body(1265,458,662,312)、controls(1265,778,450,658)，无叠；截图 3 张 `k3ii-v28-prefs-restored-*.png`；关闭窗口 | 本轮实测 |
| 04:36–04:38 | 测试：collect **603**（源 def 589）；focused **113 passed**；无字体 **108 passed, 5 skipped**；报告 `m94_m95_v28_ui_prefs.md`、入口/收口 v28.0 写入 | 本轮实测 |
| 04:38–04:39 | README（603/589）、审计 item18、计划 §9、报告/入口/收口 v28；doc audit 162/162/0；consistency 一致 | 本轮实测 |
| 04:37:17–04:44:44 | **全量 gate（603）**（job `pwsh-8713ca96d8764c85`，wrapper exit 0）→ `_analysis/m94_gate_full_603.txt`：**603 passed, 0 skipped, 1 warning in 410.33 s**（pytest 411.2 / verify_all 22.6 / verify_lv 12.3 / consistency 1.0）；四项 **447.0 s**；**AV 148** | `m94_gate_full_603.txt` |
| 04:45–04:48 | **verify_evening exit 0、全部通过**（9 段 16 项 OK）；`--selfcheck` exit 0（全部通过）；`run_demo --fast` exit 0；日志 `m94_verify_evening.txt`/`m94_selfcheck.txt`/`m94_demo_fast.txt` | 本轮实测 |
| 04:48 | 提交 v28.0 = **`edc6b50`**（16 files changed, 655 insertions(+), 9 deletions(-)；tracked 3964） | git log |
| 04:49–04:50 | **v28 clean-clone**（HEAD edc6b50）：zip 8,516,750 B；初始 **3966 = tracked 3964 + 2**；collect **603**（1.88 s）；selfcheck 全部通过（3.4 s）；focused **113 passed**（6.7 s）；`--fast` **36.6 s**（四项 36.4 s；verify_all 23.0/verify_lv 12.5/consistency 0.9）；demo exit0（15.3 s） | `m94_clean_clone_v28_final.txt` |
| 04:49–04:52 | **v29.0 机身窗单面视图** 合入/测试：`body_view.py` 新（all/front/back/top、画布 640/360/420 同高 210、caption/按钮）；`BodyPanel` face 状态/面按钮/按面切画布+部件+镜像/肩屏；F11 快捷键(12 项)；`--body-face`；prefs 增 `body_face`；tests +4 新/更新；初测修 1 处测试前提；隐藏 smoke `v29_face_smoke.py` 通过（49→14/17/18 部件、lcd/evf/shoulder 按面、点击 front.release、F11、prefs 恢复 back）；真窗 prefs 三面截图：back 536×312（daylight+studio）、front 515×312（origin+dark）、top 499×312（midnight+dark）；单面窗高保持 312（不破坏三面板排布） | 本轮实测 |
| 04:52 | 提交 v28 clean-clone 报告 = **`ab41909`** | git log |

## 阶段 6：v29.0 机身窗单面视图（04:49–04:5x）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 04:37–04:49 | 离线 staging `wip_v29/body_view.py` + panels/app/keybindings/ui_prefs/run_ui 补丁与 tests；设计单面画布同高 210（360/420×210），单面隐藏 hint、caption 620 wrap 保持窗高 312（避免破坏三面板右列）；初版 360×320 因高度增长放弃 | staging |
| 04:49–04:52 | 合入 repo：`test_ui_body_view` 等；初测修 1 个测试前提（有 fake panel 时不会走兜底）；隐藏 smoke `v29_face_smoke.py` 通过（all 49 parts/640×210/lcd1 evf1 shoulder2 → front 14/360×210/0/0/0 → back 17/1/1/0 → top 18/420×210/0/0/2 → all；F11；front.release→S1；无面板 F11；prefs back 恢复）；真窗 prefs：back 536×312（daylight+studio）main(345,193)、front 515×312（origin+dark）main(163,156)、top 499×312（midnight+dark）main(319,193)；v28 prefs（无 body_face→all）四窗：main(241,193,1036,1240)、float(1291,10,515,440)、body(1291,458,799,312)、controls(1291,778,452,658) 无叠；4 张截图 `k3ii-v29-body-*.png` | 本轮实测 |
| 04:52–04:54 | 测试：collect **607**（源 def 593）；focused **117 passed**；无字体 **112 passed, 5 skipped**；报告 `m96_v29_body_faces.md`、入口/收口 v29.0 写入 | 本轮实测 |
| 04:54–04:55 | README（607/593）、审计 item19、计划 §9、报告/入口/收口 v29；doc audit 162/162/0；consistency 一致 | 本轮实测 |
| 04:55:17–05:02:37 | **全量 gate（607）**（job `pwsh-d172fb1d596f4d2b`，wrapper exit 0）→ `_analysis/m96_gate_full_607.txt`：**607 passed, 0 skipped, 1 warning in 404.25 s**（pytest 405.1 / verify_all 21.7 / verify_lv 12.3 / consistency 1.1）；四项 **440.1 s**；**AV 148** | `m96_gate_full_607.txt` |
| 05:02–05:05 | **verify_evening exit 0、全部通过**（9 段 16 项 OK）；`--selfcheck` exit 0（全部通过）；`run_demo --fast` exit 0；日志 `m96_verify_evening.txt`/`m96_selfcheck.txt`/`m96_demo_fast.txt` | 本轮实测 |
| 05:05 | 提交 v29.0 = **`40f70bd`**（22 files changed, 472 insertions(+), 32 deletions(-)；tracked 3974） | git log |
| 05:06–05:07 | **v29 clean-clone**（HEAD 40f70bd）：zip 8,608,263 B；初始 **3976 = tracked 3974 + 2**；collect **607**（1.89 s）；selfcheck 全部通过（3.5 s）；focused **117 passed**（7.0 s）；`--fast` **39.7 s**（四项 39.5 s；verify_all 23.2/verify_lv 15.4/consistency 1.0）；demo exit0（12.5 s） | `m96_clean_clone_v29_final.txt` |
| 05:07–05:08 | **v30.0 自动整理开关 + 全部开/关** 合入/test：prefs auto_arrange、app `toggle_auto_arrange/open_all_panels/close_all_panels`、configure/open 延后门控、ControlsPanel `自动整理…`/`全部开/关` 按钮、`--no-auto-arrange`；新 `test_ui_window_actions.py` 3 + 更新 prefs/controls tests；隐藏 smoke `v30_window_actions_smoke.py` 通过（auto_btn 切换/落盘/Configure 门控；all_btn 收起 3 → 打开 3；状态/prefs）；真窗 v30 四窗 origin：controls 498×658（新按钮不溢出）、body 790×312、float 515×440、main 1036×1240；截图 `k3ii-v30-controls-window-origin.png` | 本轮实测 |
| 05:07 | 提交 v29 clean-clone 报告 = **`6023e87`** | git log |

## 阶段 7：v30.0 自动整理开关 + 全部开/关（05:07–05:1x）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 04:55–05:07 | 离线 staging `wip_v30`：ui_prefs auto_arrange；app toggle_auto_arrange/open_all_panels/close_all_panels + configure/open 门控；ControlsPanel auto_btn/all_btn；run_ui --no-auto-arrange；tests（test_ui_window_actions 3 + prefs/controls 更新） | staging |
| 05:07–05:08 | 合入 repo；初测修 1 处测试起点（auto_arrange 需重置 True 再验证 True→False）→ 33 related passed；隐藏 smoke `v30_window_actions_smoke.py` 通过（auto_btn 切换/落盘/Configure 门控；all_btn 收 3→开 3；prefs/状态）；真窗 v30 四窗 origin：main(33,26,1036,1240)、float(1083,10,515,440)、body(1083,458,790,312)、controls(1083,778,498,658) 无叠；截图 `k3ii-v30-controls-window-origin.png` 498×658 | 本轮实测 |
| 05:08–05:10 | 测试：collect **611**（源 def 597）；focused **121 passed**；无字体 **116 passed, 5 skipped**；报告 `m97_v30_window_actions.md`、入口/收口 v30.0 写入 | 本轮实测 |
| 05:10–05:18 | README（611/597）、审计 item20、计划 §9、报告/入口/收口 v30；doc audit 162/162/0；consistency 一致 | 本轮实测 |
| 05:10:08–05:17:37 | **全量 gate（611）**（job `pwsh-4c10d26ca0624912`，wrapper exit 0）→ `_analysis/m97_gate_full_611.txt`：**611 passed, 0 skipped, 1 warning in 412.06 s**（pytest 412.9 / verify_all 22.8 / verify_lv 12.2 / consistency 1.1）；四项 **449.0 s**；**AV 148** | `m97_gate_full_611.txt` |
| 05:18–05:20 | **verify_evening exit 0、全部通过**（9 段 16 项 OK）；`--selfcheck` exit 0（全部通过）；`run_demo --fast` exit 0；日志 `m97_verify_evening.txt`/`m97_selfcheck.txt`/`m97_demo_fast.txt` | 本轮实测 |
| 05:20 | 提交 v30.0 = **`c713583`**（16 files changed, 449 insertions(+), 17 deletions(-)；tracked 3980） | git log |
| 05:21–05:22 | **v30 clean-clone**（HEAD c713583）：zip 8,668,958 B；初始 **3982 = tracked 3980 + 2**；collect **611**（1.64 s）；selfcheck 全部通过（3.0 s）；focused **121 passed**（5.7 s）；`--fast` **31.8 s**（四项 31.7 s；verify_all 19.4/verify_lv 11.3/consistency 1.0）；demo exit0（12.3 s） | `m97_clean_clone_v30_final.txt` |
| 05:21–05:23 | **v31.0 Control Panel #20 宿主联动** 合入/test：`PANEL_HOST_KEYS` +jpeg_pixels/jpeg_quality；A/LV #20（像素文本 14M/6M/2M；品质文字 BETTER/GOOD；默认 L+3星不变；C 忽略）；+2 tests → collect **613**（源 def 599）；focused 123；无字体 118+5；3 张 PNG（A 14M+GOOD / LV 6M+BETTER / A 2M）；后续文档/gate | 本轮实测 |
| 05:23 | 提交 v30 clean-clone 报告 = **`d1ed931`** | git log |
| 05:23–05:25 | v31 文档：报告 `m98_v31_panel_jpeg20.md`、入口/收口 v31.0；准备 README/审计/计划；3 张 PNG 证据；测试：collect **613**、源 def **599**、focused **123**、无字体 **118+5** | 本轮实测 |
| 05:25–05:31 | README（613/599）、审计 item21、计划 §9、报告/入口/收口 v31；doc audit 162/162/0；consistency 一致；**reviewer-v30 返回：无 Blocker，1 Major（prefs 恢复后 auto_arrange=false 仍 after350 排一次）+ 4 Minor（门的路径、旧 prefs 覆盖 CLI、关掉的机身窗 F11 走 panel、open_all 吞异常脏状态）** → 在 v32 修复 | `_analysis/m97_review_v30.md` |
| 05:23:50–05:30:31 | **全量 gate（613）**（job `pwsh-c7baec6cae714c6d`，wrapper exit 0）→ `_analysis/m98_gate_full_613.txt`：**613 passed, 0 skipped, 1 warning in 368.68 s**（pytest 369.4 / verify_all 19.9 / verify_lv 10.5 / consistency 0.8）；四项 **400.6 s**；**AV 148** | `m98_gate_full_613.txt` |
| 05:30–05:33 | **verify_evening exit 0、全部通过**（9 段 16 项 OK）；`--selfcheck` exit 0（全部通过）；`run_demo --fast` exit 0；日志 `m98_verify_evening.txt`/`m98_selfcheck.txt`/`m98_demo_fast.txt` | 本轮实测 |
| 05:33 | 提交 v31.0 = **`88d117b`**（14 files changed, 318 insertions(+), 16 deletions(-)；tracked 3988；含 reviewer-v30 报告） | git log |
| 05:34–05:35 | **v31 clean-clone**（HEAD 88d117b）：zip 8,746,696 B；初始 **3990 = tracked 3988 + 2**；collect **613**（1.36 s）；selfcheck 全部通过（2.9 s）；focused **123 passed**（5.6 s）；`--fast` **31.0 s**（四项 30.9 s；verify_all 19.6/verify_lv 10.6/consistency 0.7）；demo exit0（11.1 s） | `m98_clean_clone_v31_final.txt` |
| 05:34–05:36 | 合入 **v32.0 WIP**：positions 记住窗口位置（prefs/remember/恢复/控制窗按钮）；reviewer 修复（init after350 门控、debounce/延迟入口门控、Float scale/Body set_face 门控、显式 `--no-auto-arrange` 优先 prefs、关闭的机身窗 F11 存储路径、open_panel show 失败回滚）；初测 39 related passed；hidden smoke `v32_positions_smoke.py` 通过（恢复位置无 arrange、连按 F11 关窗路径、显式 priority）；tests 613→**619**（+6，源 def 605）；focused 129；无字体 124+5 | 本轮实测 |
| 05:36 | 提交 v31 clean-clone 报告 = **`f07577f`** | git log |

## 阶段 9：v32.0 记住窗口位置 + reviewer-v30 复核修复（05:34–05:5x）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 05:34–05:36 | 合入/完成 v32：positions（ui_prefs 默认/sanitize/snapshot；app 加载/remember geometry/auto 关恢复；controls 记住窗口位置按钮 587×658）；reviewer-v30 修复（init after350 门控 + `_delayed_arrange`/`_debounced_arrange` 门控；Float `_on_scale`/Body `set_face` auto 门控；`--no-auto-arrange` 显式优先 prefs（TkApp `auto_arrange=None`）；body 关 F11 存储路径按 is_open；open_panel show 失败回滚）；初测 39 related passed；hidden smoke `v32_positions_smoke.py` 通过（0.9s 无 arrange、remember 坐标精确、F11 关窗路径、显式 priority）；tests 613→**619**（+6，源 def 605）；focused 129；无字体 124+5 | 本轮实测 |
| 05:36–05:38 | 真窗 CUA positions 演示（prefs auto=false；float[1550,10]/body[1550,458]/controls[1550,778]）：8s 后 main(33,26,1036,1240)、float(1557,10,515,440)、body(1557,458,790,312)、controls(1557,778,587,658)（x=geometry+7px 外框，无自动重排）；截图 `k3ii-v32-controls-remember-positions.png` 587×658（qrow2 五按钮含 记住窗口位置 完整）；报告 `m99_v32_positions_reviewfix.md`、入口/收口 v32.0 | 本轮实测 |
| 05:38–05:45 | README（619/605）、审计 item22、计划 §9、报告/入口/收口 v32；v30 文档优先级更正注；doc audit 162/162/0；consistency 一致 | 本轮实测 |
| 05:38:36–05:44:53 | **全量 gate（619）**（job `pwsh-25056659aabe46f2`，wrapper exit 0）→ `_analysis/m99_gate_full_619.txt`：**619 passed, 0 skipped, 1 warning in 345.73 s**（pytest 346.3 / verify_all 19.5 / verify_lv 10.4 / consistency 0.7）；四项 **377.0 s**；**AV 148** | `m99_gate_full_619.txt` |
| 05:45–05:48 | **verify_evening exit 0、全部通过**（9 段 16 项 OK）；`--selfcheck` exit 0（全部通过）；`run_demo --fast` exit 0；日志 `m99_verify_evening.txt`/`m99_selfcheck.txt`/`m99_demo_fast.txt` | 本轮实测 |
| 05:47 | **reviewer-v30 v32 addendum**：1 Major+4 Minor 全确认已修；新 2 Minor（无 prefs 时『记住』成功文案不实；记住时整表替换丢不可见旧位置）+ Nit | `_analysis/m99_review_v32_addendum.md` |
| 05:48 | 提交 v32.0 = **`3c80a3d`**（21 files changed, 472 insertions(+), 28 deletions(-)；tracked 3994；含 addendum） | git log |
| 05:48–05:49 | **v32 clean-clone**（HEAD 3c80a3d）：zip 8,815,712 B；初始 **3996 = tracked 3994 + 2**；collect **619**（1.38 s）；selfcheck 全部通过（2.9 s）；focused **129 passed**（5.6 s）；`--fast` **30.3 s**（四项 30.2 s；verify_all 19.3/verify_lv 10.2/consistency 0.7）；demo exit0（10.8 s） | `m99_clean_clone_v32_final.txt` |
| 05:49–05:52 | 合入 **v33.0 WIP**：forest 第 5 套主题（palette/UI_THEMES/choices/tests）；机身窗标题随面（BODY_FACE_TITLES/body_window_title；all==v24 原文；set_face/F11 更新）；addendum 2 Minor 修复（记住窗口位置：无 prefs 时仅本次会话文案；merge 保留不可见旧位置）；+1 gating test（Float scale/Body set_face auto 控制）→ tests 619→**620**；hidden smoke `v33_theme_title_smoke.py` 通过（+4→forest bg #0e1712 accent #7ad39a；标题 三面→正面→背面→顶面→三面） | 本轮实测 |
| 05:50 | 提交 v32 clean-clone 报告 = **`30c0b2e`** | git log |

## 阶段 10：v33.0 forest 主题 + 机身窗标题随面 + addendum 修复（05:49–05:5x）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 05:49–05:50 | 合入 v33：`ui_theme` forest（23 token；UI_THEMES 5；label）；run_ui choices/doc；body_view BODY_FACE_TITLES/body_window_title；panels `top.title` 随面；addendum fix A（remember 文案分支）B（merge 旧位置）；gating 单测 +1；相关 40 passed 后修 1 处测试断言（nordic+2==forest）；tests collect **620**（源 def 606），focused **130**，无字体 **125+5** | 本轮实测 |
| 05:50–05:51 | 隐藏 smoke `v33_theme_title_smoke.py` 通过：+4→forest bg #0e1712 accent #7ad39a 状态；+1→origin；标题 三面→正面→背面→顶面→三面 | 本轮实测 |
| 05:50–05:51 | 真窗 CUA `--ui-theme forest --body-window --body-face back`：main(33,26,1036,1240)、body(1083,57,526,312)、body title `…（宿主示意 · 背面）`；截图 `k3ii-v33-forest-main.png`（`7A78D38E…B1B8`）、`k3ii-v33-forest-body-back-title.png`（`1CF33AD5…4AF`） | 本轮实测 |
| 05:51–05:55 | v33 文档：报告 `m100_v33_forest_title.md`、入口/收口 v33.0、README（620/606）/审计 item23/计划 §9；doc audit 162/162/0；consistency 一致 | 本轮实测 |
| 05:52:20–05:58:37 | **全量 gate（620）**（job `pwsh-ef6cd2661184401c`，wrapper exit 0）→ `_analysis/m100_gate_full_620.txt`：**620 passed, 0 skipped, 1 warning in 345.68 s**（pytest 346.3 / verify_all 19.2 / verify_lv 10.5 / consistency 0.7）；四项 **376.7 s**；**AV 148** | `m100_gate_full_620.txt` |
| 05:59–06:01 | **verify_evening exit 0、全部通过**（9 段 16 项 OK）；`--selfcheck` exit 0（全部通过）；`run_demo --fast` exit 0；日志 `m100_verify_evening.txt`/`m100_selfcheck.txt`/`m100_demo_fast.txt` | 本轮实测 |
| 06:01–06:02 | 提交 v33.0 = **`8820985`**（21 files changed, 276 insertions(+), 38 deletions(-)；tracked 4000） | git log |
| 06:02–06:03 | **v33 clean-clone**（HEAD 8820985）：zip 8,984,226 B；初始 **4002 = tracked 4000 + 2**；collect **620**（1.45 s）；selfcheck 全部通过（3.0 s）；focused **130 passed**（5.7 s）；`--fast` **30.2 s**（四项 30.1 s；verify_all 19.3/verify_lv 10.1/consistency 0.7）；demo exit0（10.8 s） | `m100_clean_clone_v33_final.txt` |
| 06:03–06:04 | **最终综合旅程 hidden smoke** `v34_final_journey_smoke.py`：forest+studio+body_back+auto=false+positions+float 2× pin 全组合恢复（位置/标题/画布 360×210/960×640）；F11 back→top→标题顶面/shoulder2；F9×5→forest；auto_btn→True；F10 排布；关 body+F11→all+『未开』；F7 重开→三面640×210；all_btn 收→(打开全部面板)→开；auto 回 False；prefs/重启复现 forest/studio/all/False/原 positions；trailing Tk forced-destroy 噪声仅 smoke | 本轮实测 |
| 06:04 | 提交 v33 clean-clone 报告 = **`d1807f1`**（HEAD；tracked 4000） | git log |

## 最终收尾阶段（v33 之后：只做复核/验收/元数据）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 06:04–06:07 | 90 秒真实 UI 长稳（forest + auto 三面板+浮屏 4 窗）：t≈15s/85s bounds 一致（main 111,104,1036,1240；float 1161,10,515,440；body 1161,458,790,312；controls 1161,778,587,658）；pid21660 WorkingSet 200,695,808→200,724,480 B（+≈28KB），CPU 2.89→11.31s，无崩溃；截图 `docs/images/k3ii-v33-forest-soak-90s.png`（`57DC0F20…51B8`） | 本轮实测 |
| 06:03–06:07 | 最终综合旅程 hidden smoke：forest+studio+back+auto=false+positions+2×pin 恢复；F11/标题、F9×5 forest、F10、关 body F11、F7 重开、all 收/开、auto 回 false、prefs/重启恢复；日志 `m101_final_journey_smoke.txt` | 本轮实测 |
| 06:07–06:08 | **reviewer-v30 最终复核 v33**：通过，无 Blocker/Major/Minor；2 Nit（F9 desc 补 forest；v33 门禁占位）→ 收尾修；`_analysis/m101_review_v33_addendum.md` | 本轮实测 |
| 06:08–06:10 | 收尾修：`keybindings` F9 desc 补 forest（+ 断言）；8 个旧收口 `__DOCGATE__` 占位清零；最终验收总览 `docs/PENTAX-K3II-最终验收-v24-v33-2026-12-19.md`/`_analysis/m101_final_acceptance.md`；README 链接；doc audit 162/162/0；consistency 一致；提交收尾 **`62c3977`** | git log |
| 06:08:44–06:15:02 | **收尾后复跑全量 gate（620，HEAD 62c3977）**（job `pwsh-922e4cc2c87b4ce5`，wrapper exit 0）→ `_analysis/m101_gate_full_620.txt`：**620 passed, 0 skipped, 1 warning in 346.98 s**（pytest 347.6 / verify_all 19.3 / verify_lv 10.2 / consistency 0.7）；四项 **377.6 s**；**AV 148** | 本轮实测 |
| 06:15–06:18 | 收尾后 **verify_evening exit 0**（06:17:44，9 段 16 项 OK）、**selfcheck exit 0**（06:17:47）、**demo exit 0**（06:17:58）；日志 `m101_*`；填验收；doc audit+consistency 复跑；提交验收记录；final clean-clone HEAD 下续 | 本轮实测 |
| 06:18–06:20 | **final clean-clone（HEAD ae065df）**：zip 9,134,740 B；初始 **4007=tracked4005+2**；collect620（1.35 s）；selfcheck OK（3.0 s）；focused130（5.6 s）；fast30.4 s（30.3 s；19.2/10.4/0.7）；demo0（10.7 s） | `m101_clean_clone_final.txt` |
| 06:21–06:26 | **300 秒真实 UI 长稳**（forest+auto 四窗，06:21:05–06:25:55）：四窗 bounds 与 90s 一致；pid29584 WorkingSet 201,670,656→201,535,488 B（稳定）；CPU 3.08→32.59 s；300s 存活后收窗；截图 `docs/images/k3ii-v33-forest-soak-300s.png`（`E9732F51…7F5D`） | 本轮实测 |
| 06:55:16–07:01:30 | **稳定复跑全量 gate（HEAD 2772692）**（job `pwsh-fa21130888d5436b`，wrapper exit 0）→ `_analysis/m101_gate_repeat_620.txt`：**620 passed, 0 skipped, 1 warning in 343.32 s**（pytest 343.9 / verify_all 19.0 / verify_lv 10.3 / consistency 0.7）；四项 **373.9 s**；**AV 148** | 本轮实测 |
| 08:03–08:05 | **最终 HEAD 4cb8ecb 再验**：verify_evening exit 0 / selfcheck exit 0 / demo exit 0；新日志 `m101_*_final.txt`；**QA 清单 `m101_final_check.txt` 全部 OK**（worktree clean、collect 620、3 份 gate 日志 620 passed、sha 一致、无未替换占位） | 本轮实测 |
| 09:50:33–09:56:46 | **收口前最终全量 gate（HEAD 9a4c8fd）**（job `pwsh-4d5ae2a219b4485e`，wrapper exit 0）→ `_analysis/m101_gate_final_620.txt`：**620 passed, 0 skipped, 1 warning in 341.52 s**（pytest 342.1 / verify_all 19.2 / verify_lv 10.2 / consistency 0.7）；四项 **372.2 s**；**AV 148** | 本轮实测 |
| 09:57–11:30 | 只读确认/收尾前最终 gate（620 passed / 341.52 s）；11:30:08 本机到达 11:30 → 填 §6 最终收尾、doc audit 162/162/0、consistency 一致、worktree clean、`update_goal complete`。**交付完成。** | 本轮实测 |

## 下午追加阶段：v34.0 realscreen MENU 按键修复（13:43–14:xx）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 13:43–13:46 | 按用户要求启动一次四窗 realscreen（`--ui-theme origin --auto --float-monitor --body-window --controls-window`）；用户试按后关闭（exit 0）；清理 debug.log | 本轮实测 |
| 13:47–13:56 | 分析 MENU 无效根因：`TkApp._press_key('KEY90')→_on_direct_without_fold→RealStatusSource.handle_key` 无 KEY90 分支（status/panel/select/liveview/pb_std 全 False；图例/测试锁定 no-op）；`REALSCREEN_KEY_ORDER` 11 键无 4WU/4WD；`--camera/--fwmenu` 的 `FirmwareMenuSource` 是另一路径。给出 P1 设计计划（手册 p.19/p.21 顶部 6 项 + Image Capture Settings 4 项；MENU/4WU/4WD/4WOK/4WL/4WR；13 键 7+6；Playback/页签留 P2） | 用户确认「按照方案进行持续自主推进」 |
| 13:56–14:0x | 实现：新 `k3ii/ui/hostmenu.py`（ROOT_ITEMS/SUBMENU_ITEMS/HostMenuModel/值表）；`realscreen.py` CAPTION_MENU/render_menu/菜单状态/_handle_menu_key/help/legend；`keylabels` 13 键；`app` 7 列/直接键反馈；`run_ui` 文案。修 3 处初测问题：软键右对齐坐标、panel C 退出标注、renderer import 白名单/测试噪声。新测试 11（hostmenu 5 + realscreen_menu 6），更新 realscreen/matrix/hostparams | 本轮实测 |
| 14:0x–14:10 | 隐藏 Tk 点击 smoke `v34_menu_click_smoke.py`：13 键两行 y=6/69；`_on_key_click` 按矩形中心 MENU→4WD→4WOK→4WD+4WR→4WL→4WOK→MENU，页/层/选中/jpeg_pixels 24M→14M→24M/status 全过；可见 Tk/CUA 截图 3 张（13 键状态 1036×1308 四窗无叠、菜单 root、子菜单 14M）；CUA 系统输入点击超时未计证据；真实点击路径仍待用户手点 | 本轮实测 |
| 14:10– | 测试：collect **631**（+11）、源 def **617**；focused **141 passed**；无字体 **136 passed, 5 skipped**；写报告 `m102_v34_menu.md`/入口/收口 v34.0、README/验收/审计/计划；doc audit+consistency；全量 gate（631）→ verify/clean-clone/提交（下续） | 本轮实测 |
| 14:13:32–14:20:35 | **v34.0 全量 gate（631）**（job `pwsh-fe454aab2a0540ff`，wrapper exit0）→ `_analysis/m103_gate_full_631.txt`：**631 passed, 0 skipped, 1 warning in 387.51 s**（pytest 388.4 / verify_all 22.6 / verify_lv 11.3 / consistency 0.8）；四项 **423.1 s**；**AV 148** | 本轮实测 |
| 14:21–14:24 | **v34.0 verify_evening exit 0**（14:23:39，9 段 16 项 OK）；`--selfcheck` exit 0（14:23:42，全部通过）；`run_demo --fast` exit 0（14:23:53）；日志 `m103_verify_evening.txt`/`m103_selfcheck.txt`/`m103_demo_fast.txt` | 本轮实测 |
| 14:24 | 提交 v34.0 = **`1ae1ef8`**（22 files changed, 905 insertions(+), 52 deletions(-)；tracked 4016；含报告/入口/收口/截图 3 张/新模块/新测试） | git log |
| 14:25–14:26 | **v34 clean-clone（HEAD 1ae1ef8）**：zip 9,754,523 B；初始 **4018=tracked4016+2**；collect **631**（1.79 s）；selfcheck OK（3.2 s）；focused **141 passed**（6.9 s）；`--fast` **33.9 s**（四项 33.8 s；verify_all 21.7/verify_lv 11.2/consistency 0.9）；demo exit0（11.4 s） | `m103_clean_clone_v34_final.txt` |
| 14:26–14:32 | **reviewer-v30 只读复核 v34（HEAD 1ae1ef8）**：**通过，无 Blocker/Major；1 Minor + 2 Nit**。Minor：`run_ui.py` docstring/`--realscreen` argparse help 仍写 11 键/MENU 旧文案；Nit：handler 异常被吞只显『无界面动作』；BFS attrs 未含 `_before_menu/_menu`。独立 BFS 20 万状态 / 1,424,696 转移，caption+退出还原 0 违反；5 个 v34 相关文件 62 passed；`m103_review_v34.md` | 复核 |
| 14:32–14:35 | **reviewer 收尾修**：`run_ui.py:11` docstring + `--realscreen` argparse help 更新为 13 键 7+6/MENU 宿主菜单；`_on_direct_without_fold` handler 异常改显『宿主界面动作异常（…）』；`test_ui_realscreen.py` BFS attrs 加 `_before_menu` + 菜单 layer/index（非 menu 页折叠 None；notice 由专门测试）；另加可见 Tk `event_generate('<Button-1>')` 绑定 smoke `v34_menu_event_visible.py` 通过。`run_ui.py --help` 文案核对。 | 本轮实测 |
| 14:36:17–14:42:56 | **v34.0 复核后最终全量 gate（631，HEAD 043bf18）**（job `pwsh-b69ced6783cf41c5`，wrapper exit0）→ `_analysis/m103_gate_final_631.txt`：**631 passed, 0 skipped, 1 warning in 366.50 s**（pytest 367.3 / verify_all 20.1 / verify_lv 10.7 / consistency 0.8）；四项 **398.9 s**；**AV 148**；wrapper exit0 elapsed 399.1s | 本轮实测 |
| 14:46:01–14:46:18 | 复核后最终 **verify_evening exit 0**（9 段 16 项 OK）、**selfcheck exit 0**（全部通过）、**demo exit 0**；日志 `m103_*_final.txt` | 本轮实测 |
| 14:43–14:46 | reviewer-v30 收尾复核 **通过**：三处（Minor+2 Nit）修到位，无遗留；addendum 追加 `m103_review_v34.md` | 复核 |
| 14:47:44–14:47:55 | **最终 clean-clone 建档（HEAD 135ee36）**：zip **9,764,574 B**；tracked 4018；初始 **4020=tracked4018+2**；clone `_audit_cleanclone_v34_final2` | 本轮实测 |
| 14:47:55–14:49:12 | **最终 clean-clone 验证（HEAD 135ee36）**：collect **631**（1.85 s，exit0 2.4 s）；selfcheck **OK**（3.0 s）；focused **141 passed**（17.0 s）；`--fast` **39.8 s**（39.7 s；verify_all 25.7 / verify_lv 13.2 / consistency 0.8）；demo exit0（14.0 s）→ `m103_clean_clone_v34_final2.txt` | 本轮实测 |
| 14:49–14:50 | 写 final2 报告、填收口/验收/推进；doc audit+consistency 复跑；提交收据（最终 HEAD 见 git log）；worktree clean；**交付完成** | 本轮实测 |

### v24.0 完成项（已编码）

- M84 `window_layout.py`（纯逻辑；`WindowLayout` + `arrange_positions` + `overlapping_pairs`）+ TkApp 面板管理（open/close/toggle/arrange/configure防抖/主窗 close 清理）＋按钮（仅 realscreen；其它模式工具栏不变）。
- M85 浮动屏幕窗：1×/2×、Pin、抓一帧、隐藏重开、跟帧/caption、缓存；`--float-monitor`。
- M86 机身窗：三面矢量 + 屏/EVF/肩屏镜像 + dark/studio + 点击 3 个已证实映射 + 按压反馈；`--body-window`。
- 测试：`tests/test_ui_window_layout.py` 9、`tests/test_ui_panels.py` 9；collect 554→**572**（源 def 540→558）；focused 82。
- 截图/CUA 三窗证据；报告 `m84_m86_window_display.md`。

### 边界 / 未做（v24.0 当前）

- 全为宿主 Tk 窗口/宿主镜像/矢量示意；非固件像素/非真取景/非贴图；不写镜像/检查点/引擎。三面非六面，无主题包/语言。
- controls 控制窗尚未实现（WindowLayout 预留；open_panel('controls') 提示未实现）；v25 计划。
- 实输入：CUA 只读截图（未发送系统鼠标）；隐藏 Tk `.invoke()` 验证真实 Tk 按钮回调；外部真实输入证据见 v23 m80。
- 全量 gate 572 / verify / clean-clone 待 v24.0 收口前跑（见下续）。

## v34.1 用户实测反馈修复（15:00–15:xx 追加）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 15:00–15:05 | 用户回报：① 窗口宽度自动不断变化；② menu 菜单进入后会卡死。复现：CUA 0.5s 轮询 main **794↔1036**；10s 处三面板 x1083→841；探针 root 792↔938（status req 52→549→177）、menu caption req 568→981 → 1001；auto 快速点击后 HANDLE_KEY 4WD/4WR/4WOK 缺失 | 本轮实测 |
| 15:05–15:15 | 根因2：`--auto` 的 `session.run(100000)` 撞 `UC_ERR_INSN_INVALID` 后 `_run_worker` 逐条重试（resume 1140503911→912→913… 每条 0.01s，目标 1140600156；run 5.90→12.62 直至 close 才停）占住 UI worker；4WD/4WR/4WOK tap_matrix 排队 → 菜单死 | faulthandler + WORK 路径日志 |
| 15:15–15:20 | 修①：`TkApp main_size` + run_ui realscreen `(1034,1293)`（客户区；CUA 外框 **1036×1325**；24×0.2s 轮询同 bounds；四窗无叠 x=293..1329 / 1343..1930；其它模式 main_size=None 不变）。修②：`EmulatorSession.last_run_error`；`_run_worker` 遇 error/stop_reason=uc-error 即 break；`_auto_step` 停自动并状态栏提示。新增 test_ui_session +2、run_ui 断言 +1；collect **633**（631+2）/源 def **619**；19 UI focused **141 passed**；+session **158 passed**；无字体 153+5 | 本轮实测 |
| 15:20–15:25 | 修后快速点击探针 `v34_real_autoclick_probe.py`：w=1034 恒定；4WD→4WOK→4WD/4WR si=1→4WOK root→KEY90 status→**14M**；无点击 `run 5.91→5.92` 立即返回；`v34_width_probe_fixed.py` root 恒 1036；报告 `m104_v34_1_width_freeze.md` / 修复文档 / README / 验收 / 收口 | 本轮实测 |
| 15:27:08–15:33:41 | **v34.1 全量 gate（633）**（job `pwsh-c3419fbf3dcd4674`，wrapper exit0）→ `_analysis/m104_gate_full_633.txt`：**633 passed, 0 skipped, 1 warning in 361.16 s**（pytest 361.9 / verify_all 19.9 / verify_lv 10.8 / consistency 0.8）；四项 **393.4 s**；AV 148；wrapper exit0 elapsed 393.5s | 本轮实测 |
| 15:34–15:36 | **v34.1 verify_evening exit0**（15:36:33，9 段 16 项 OK）、**selfcheck exit0**（15:36:36，全部通过）、**demo exit0**（15:36:47）；日志 `m104_verify_evening.txt`/`m104_selfcheck.txt`/`m104_demo_fast.txt` | 本轮实测 |
| 15:37–15:38 | 提交 v34.1 修复 = `4cde4bd`（11 files, +177/-5）；doc audit 162/162/0 consistency 一致 | git log |
| 15:38–15:39 | **v34.1 final clean-clone（HEAD 4cde4bd）**：zip 9,776,880 B；tracked 4021；初始 4023=tracked4021+2；collect 633（1.80s，exit0 2.3s）；selfcheck OK 3.0s；focused 141（13.4s）；--fast 31.1s（31.0s；19.6/10.6/0.8）；demo exit0 11.1s → `m104_clean_clone_v341_final.txt` | 本轮实测 |
| 15:39–15:4x | 写 clean 报告/填占位；doc audit+consistency；最终提交；启动修复版四窗让用户复测窗口宽度/MENU 卡死 | 交付 |

## v34.2 uc-error 根因修复（23:20–23:xx 追加）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 23:20–23:27 | 纯 Session 复现：boot→3×run(100k)→tap 4WD→4WOK→run → uc-error 1140500095/173 PC=0x40A01804 LR=0x0209C004；2/4 runs 后不触发；寄存器 diff：R0/R1/R2/LR 被改 | `v341_auto_taps_probe.py`/`v341_auto_taps_matrix_probe.py`/`v341_tap_regs_probe.py` |
| 23:27–23:33 | 修 `KeyPad._invoke`：保存/还原 R0–R12+LR（`_CALL_SAVE_REGS`）；修后 tap→run 1140600156 max-instructions last None；post 0..9→1141700000 全 max-instructions；新增 regression（17 regs before==after + next run OK）。定向 keypad/matrix/session **92 passed**；collect **634**/def **620**；19 UI focused **142**；+session **159**；无字体 **154+5** | 本轮实测 |
| 23:34–23:38 | reviewer-v30 只读复核 v34.2：**通过（无 Blocker/Major）**；1 既有 Minor（_invoke 清 pending IRQ/WFI/CPSR/stop_reason 未还原；`_pending_irq=29/_due_irq=29` tap 后变 None）+ 1 文档 Nit；`m105_review_v34_2.md` | 复核 |
| 23:38–23:40 | **reviewer 收尾同轮修**：`saved_sched` 六字段（_pending_irq/_irq_due/_due_irq/_wfi_resume/_cpsr_pending/_stop_reason）开头保存、finally 还原；回归断言 after_sched==before_sched 且 before pending 非 None；实测 tap 前后全同；92 targeted 通过；文档 Nit 改 | 本轮实测 |
| 23:39:22–23:45:55 | **v34.2 复核后最终全量 gate（634，含 saved_sched）**（job `pwsh-53baebe05cad45ed`，wrapper exit0）→ `m105_gate_final_634.txt`：**634 passed, 0 skipped, 1 warning in 397.38 s**（pytest 398.0 / verify_all 22.1 / verify_lv 11.6 / consistency 0.7）；四项 **432.4 s**；**AV 149**；退出0 elapsed 432.5s（之前 GPR 后 gate 634 passed/389.96s/423.8s→`m105_gate_full_634.txt`） | 本轮实测 |
| 23:47–23:49 | **v34.2 verify_evening exit0**（23:49:16，9 段 16 项 OK）、**selfcheck exit0**（23:49:19，全部通过）、**demo exit0**（23:49:32）；日志 `m105_verify_evening.txt`/`m105_selfcheck.txt`/`m105_demo_fast.txt` | 本轮实测 |
| 23:50–23:51 | **v34.2 final clean-clone（HEAD 0cfc7f9）**：zip 9,790,812 B；tracked 4025；初始 4027=tracked4025+2；collect 634（1.64s）；selfcheck OK 3.1s；focused 142（16.0s）；--fast 33.4s（33.3s；21.3/11.3/0.7）；demo exit0（12.0s）；`m105_clean_clone_v342_final.txt` | 本轮实测 |
| 23:51–23:54 | 写 clean 报告/填占位；doc audit+consistency；最终提交；交付（v34.2） | 本轮实测 |
