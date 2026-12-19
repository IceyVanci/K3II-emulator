# m111 · v35.0 Phase C2：宿主窗口响应式（work-area fit / compact 滚动 / --ui-scale / 安全面板排布与位置 clamp）

> 2026-12-20 02:00 本机起；基线 `6bacc3e`（Phase C1 最终收据）。性质：宿主 Tk 窗口布局/缩放；不改固件/镜像/检查点/引擎，不改 PIL 示意屏像素（全屏 100% 下 screen/keys 像素仍同）；未发布。
> 初轮提交 `95cbde6`（gate 670 passed/435.67s、clean-clone 全过）。**reviewer-v35-c2**（`_analysis/m111_review_v35_c2.md`）：**0 Blocker / 4 Major / 6 Minor / 4 Nit**；本轮已修全部 Major M1–M4 与可落地的 Minor/Nit，修订后收据见 §6（初轮收据为历史）。

## 1. 目标与范围

- 按计划 Phase C1 项与 m109 侦察：在 2560×1440@96DPI 本机（实际 work area 2560×1392，任务栏 48px）实现：
  1. 主窗按工作区 fit 并定位在工作区内；工作区不足/显式缩放时进入 compact：内容放入可纵向+横向滚动宿主，全部控件可达；
  2. 新增 `--ui-scale auto|0.75..2.0`（Tk scaling 真正生效，`auto` 跟随 DPI）；`--sim-workarea WxH` 在 `--realscreen` 下作为显式模拟工作区驱动真实窗口适配；
  3. 独立面板（float/body/controls）排布改用工作区；默认三面板在 2560×1392 用 2D 打包（右侧两列/上下组合）全部落在工作区内、不压主窗；小屏逐级降级到 tile_work/cascade；
  4. 自动整理关时恢复的保存位置 clamp 回当前工作区；
  5. 修复 reviewer-v35-c1 残余 N6/N7（resolve_ui_scale round docstring；Mapping/set/parse_sim 严格校验）。

## 2. 实现（含 reviewer-v35-c2 修订）

- `k3ii/ui/viewport.py`（仍纯 stdlib：collections.abc/ctypes/math/os/sys）：
  - `plan_responsive(work_area, main_size, ui_scale, dpi_ratio, chrome, margin)`：返回 viewport_class/compact/effective_scale/apply_tk_scaling/fit_main/outer_size/position/work_area/design_main。full→左上留白 (8,8)；compact（仅工作区不足）→水平居中（1366→158，1024→8）；仅因缩放 compact 但工作区 full→保持左对齐 (8,8) 给右侧面板留空间。完整含窗框 16×40 与留白。
  - `expand_client_anchor(client_rect, chrome)`（M3）：把 Tk `winfo_rootx/rooty/width/height` 的**客户区**扩为保守外框：左右各 8、上 32、下 8（合计 chrome 16×40）；用于面板避让，不用于窗口 geometry。
  - N6/N7：`resolve_ui_scale` docstring 明示 round(v,2)/NaN 文案；`_as_int_pair`/`normalize_work_area` 拒绝 Mapping（collections.abc）、set/frozenset；`parse_sim_workarea` 仅接受纯数字 `WxH`（拒绝 `1_366`/`+1366`）。
- `k3ii/ui/panel_layout.py`（纯几何；itertools + viewport）：
  - `pack_region(items, avail_w, avail_h, gap)`：1–3 面板枚举排列×行型（stack/side-by-side/2+1/1+2），选面积最小→高度最小→稳定序；不重叠且不超可用区，否则 None；拒绝重复 id/非正尺寸/gap<0/负可用区。
  - `plan_panel_positions(anchor, items, work_area, gap=8, margin=4)`（M1 修订）：**tile_right/tile_left 仅使用 anchor∩work 的可见矩形** 求右侧/左侧可用区；返回前逐窗 `_inside` 且不与可见 anchor 重叠，不满足则该策略放弃。anchor 完全在 work 外（多显示器/拖出屏）不再产生越界侧边，直接 tile_work/cascade；tile_work 逐窗校验在界；cascade 逐点 clamp（左上角在界，超大窗贴左/上缘并保留溢出）。gap<0/margin<0/重复 id 抛 ValueError。
  - `legacy_positions_valid`（Minor 强化）：位置/尺寸须整数且为正；anchor 须完全在 work 内；面板在 work 内、互不重叠、不压 anchor、不重复/缺失；不满足即回退 plan。
- `k3ii/ui/app.py`：
  - `TkApp.__init__(..., ui_scale='auto', sim_workarea=None)`：`_responsive` 仅显式 main_size/sim/非 auto scale 时 True；旧模式不变。root 创建后、`_build` 前 `_init_responsive_layout(background)`：sim 时设 `root.work_area_override` 且标题追 `· 模拟工作区 W×H`；调用 `plan_responsive`；若缩放则保存 `_tk_scaling_before` 后设 `tk scaling = 96/72×eff`；compact 建 Canvas+纵/横滚动条+内容 Frame（`_parent=self._content`），8 类主控件父级走 `_parent`；`<Configure>` 更新 scrollregion/内容宽=max(canvas宽, req宽)；`close()` 恢复原 scaling。
  - geometry：`%dx%d+%d+%d`（full 1034×1293+8+8；sim1366 compact 1034×672+158+8 等）。compact 启动状态栏 sticky 4s「紧凑布局：窗口适应工作区，内容可滚动[；模拟工作区 W×H][；UI 缩放 x.xx]」；之后恢复常规状态。
  - **M4**：拨轮画布/值标签/参数值标签的 `<MouseWheel>` 绑定 lambda 返回 `"break"`（阻断 bindtags 继续到 root 滚动宿主）；`_on_scroll_mousewheel` 另显式跳过这些 widget；步长取整并保证高精度 |delta|<120 时仍 ±1 格。
  - **M3/M2（旧模式零影响）**：`arrange_panels` 仅在 `_responsive` 时读 `work_area_for_root`、把客户区 anchor `expand_client_anchor` 后再旧列/plan 校验；非响应式严格旧屏幕坐标/旧 anchor/旧 `arrange_positions`。`open_panel` 自动整理关的保存位置 clamp 同样仅 `_responsive` 生效，旧模式原样应用（test 断言非响应式 (-500,999) 仍为原值）。
  - `arrange_panels`：旧 gap/margin 收紧与 arrange 在工作区局部坐标；legacy 合法保留（旧 100% 2560×1440 测试场景）；否则 `plan_panel_positions`；状态栏：tile_* `小屏安全降级（mode；面板全部限制在工作区内）`，cascade `极小屏逐窗贴边（mode；面板左上角在工作区内，超出工作区的超大面板允许贴边溢出；可手动移动/关闭）`（Minor 修正口径）。
- `run_ui.py`：新增 `--ui-scale auto|0.75..2.0`；`--sim-workarea WxH` 允许 `--ui-info` 或 `--realscreen`（其它 exit2）；显式非 auto scale 需 `--ui-info` 或 `--realscreen`；空 `--ui-scale=`/`--sim-workarea=`、非法数值/格式在导入 TkApp/启动引擎/读镜像前 exit2；`--ui-info` 透传 ui_scale 返回 effective；realscreen 传 ui_scale/sim_workarea 给 TkApp。

## 3. 验证（实测）

### 3.1 纯函数 / 映射隐藏 Tk 测试

- 新 `tests/test_ui_panel_layout.py` **8 tests** + `tests/test_ui_c2_responsive.py` **7 tests** + `test_ui_viewport.py` 10（含 N7）→ collect **673**；源 def **659**；22 UI focused **181 passed**；+session 17 = **198 passed**（修订后实跑）。
- `plan_responsive`（dpi=1）：2560×1392→full/compact False/fit(1034,1293)/outer(1050,1333)/pos(8,8)；1366×728→compact/fit(1034,672)/outer(1050,712)/pos(158,8)；1024×768→compact/fit(992,712)/outer(1008,752)/pos(8,8)；2560×1392+1.25→class full/compact True/eff1.25/pos(8,8)；1366×728+1.5→compact/eff1.5/pos(158,8)。
- 面板纯几何：**客户区** anchor(16,39,1034,1293)+work(0,0,2560,1392),gap3,margin2 → **tile_right float(1053,39)/controls(1571,39)/body(1053,700)**（reviewer 反推值复现）；1400×1000→tile_work；1366×728→cascade。**M1**：anchor(1600,100,1034,1293)@work1366×728 → cascade、所有窗在界；anchor(±4000,…)@2560×1392 → tile_work、全在界不叠；anchor(1200,100,…)@1366×728 → cascade；偏移 work(100,50,2560,1392) 全在界；负 gap/margin、重复 id 均 ValueError。
- 映射隐藏 Tk 探针（`attributes('-alpha',0.0)` 已映射；reviewer M2 后不再 withdraw；根窗 1.0–1.5s，子进程 `os._exit`；实测指标）：
  - full（sim2560×1392,auto）：compact False、无滚动、root=1034×1293+8+8、actual 1034×1293、scaling≈1.333、标题含 `模拟工作区 2560×1392`。
  - compact（sim1366×728,auto）：root=1034×672+158+8；**canvas 实际 1017×655（mapped）**；content 实际 1017×1276（mapped）；xview top=[0,1]；**yview top=[0,0.5133]→moveto(1) bottom=[0.4934,1.0]**；params_bottom≤content；打开菜单后 page=menu、content/region=1017×1293、yview=[0,0.5066]；状态含「紧凑布局」「模拟工作区 1366×728」。
  - sim1024×768：root=992×712+8+8；canvas 975×695；content 975×1276；yview top=[0,0.5447]→bottom=[0.4553,1.0]。
  - sim1366×728 + **1.25**：root 1034×672+158+8；scaling≈1.6663；canvas 1017×655；content **1024×1449**；xview top=[0,0.9932]（存在 7px 水平可滚）→bottom=[0.0068,1.0]；yview top=[0,0.4520]→bottom=[0.5480,1.0]；状态含 UI 缩放 1.25x。
  - sim1366×728 + **1.5**：scaling≈1.998；canvas 1017×655；content **1218×1739**；xview top=[0,0.8350]→bottom=[0.1650,1.0]；yview top=[0,0.3767]→bottom=[0.6233,1.0]；状态含 UI 缩放 1.50x。
  - sim2560×1392 + **1.25**（工作区够大但缩放）：compact True、root 1034×1293+8+8（左对齐）；canvas 1017×1276；content **1033×1449**；xview top=[0,0.9845]→bottom=[0.0155,1.0]；yview top=[0,0.8806]→bottom=[0.1194,1.0]。
- **M4** 单测：滚轮事件在 dial canvas/dial value label/param value label 上 **0 次**调用 yview_scroll；其他 widget 上 delta 120/-120/20/-20 → [-1,1,-1,1] units；三个控件绑定均含 "break"。**m5** 运行时审计：非法 sim/scale 与空 scale 3 次调用均 rc2，且 `tkinter/PIL/unicorn/k3ii.ui.app/session/input` 全不在 sys.modules、无镜像/检查点/帧文件 open。
- app 接线 fake测试（`_responsive=True`、client anchor (16,39,1034,1293)）：expand→(8,7,1050,1333)，arrange 结果 float(1061,7)/controls(1579,7)/body(1061,668)，全在 work 内且不压扩出外框；1366×728→cascade 全在界且状态「极小屏逐窗贴边」；旧 2560×1440 fake→legacy；非响应式保存位置 (-500,999) 原样应用。

### 3.2 真实可见窗口（CUA 只读，本机 2560×1440/任务栏 48px → work 2560×1392）

- **全屏 100% + 四窗**（`run_ui.py --realscreen --float-monitor --body-window --controls-window --ui-theme origin`；截图归档 `docs/images/k3ii-v35-c2-full-main.png`、`k3ii-v35-c2-full-controls.png`；修订后 02:27 复测 bounds）：
  - 实际 bounds：main **(15,8,1036×1325)**（右1051/底1333≤1392）；float **(1068,7,515×440)**；controls **(1586,7,587×658)**（右2173）；body **(1068,668,790×312)**（底980）。全部在 work 2560×1392 内；互不重叠；主窗外框右缘1051→float 左1068 gap17；float 右1583→controls 左1586 gap3；controls 底665→body 顶668 gap3。
  - anchor 口径（M3 修正）：`arrange_panels` 取 winfo 的**客户区** anchor=(16,39,1034,1293)，扩为保守外框 (8,7,1050,1333)；Tk 面板坐标 (1061,7)/(1579,7)/(1061,668) + 本机可客户区偏移/可见边框 → CUA bounds 如上行（差值≤7px 来自真实边框/标题栏布局，报告不再把客户区冒称外框）。
  - 截图目视：主窗完整显示屏幕/标注/13 键/按键说明（P2 新图例）/拨轮/参数台，无裁切；控制窗完整；无 CUA 系统点击（C2 只读截图；真实输入见 C3 负结果）。
- **紧凑 125% 模拟**（`--realscreen --sim-workarea 1366x728 --ui-scale 1.25 --ui-theme origin`；截图 `docs/images/k3ii-v35-c2-compact-1366x728-s125.png`）：实际 bounds **(165,8,1036×704)**，全部落在模拟工作区 1366×728 内；标题 `… · 模拟工作区 1366×728`；状态栏可见「紧凑布局：窗口适应工作区，内容可滚动；模拟工作区 1366×728；UI 缩放 1.25x」；125% 字体放大，右侧/底部滚动条可见，其余可滚动。

## 4. 诚实边界 / 未做

- C2 只改宿主 Tk 窗口/字体/滚动/面板位置；不改固件/镜像/检查点/引擎，不改 PIL 示意屏像素；full 100% 主窗内容截图与旧版一致（仅主窗位置移到工作区 (8,8)、三面板由单列底部贴任务栏改为 2D 打包）。
- 真实 125/150% DPI 显示器/多显示器/多任务栏位置未本机验证（本机 96DPI 单屏 2560×1440）；`--sim-workarea`/`--ui-scale` 是显式模拟（标题/状态/JSON 标注）。多显示器：C2 只取主屏工作区；anchor 在主屏外时已保证面板不越出主屏工作区，不声称跨屏排布。
- compact 下 150% 内容宽 1218 > 可见 canvas 1017，需要横向滚动（xview 实测 .835→1）；滚轮只接纵向，横向靠滚动条拖动/触控板；极小屏四窗面积不足会 tile_work（覆盖主窗但不互叠）或 cascade（左上贴边，超大窗允许溢出），状态栏按实际模式说明，不谎称无叠。
- C2 未做真实 SendInput/UIA（C3 尝试 CUA 被 Windows FOREGROUND_DENIED 拒绝，未绕过；详 m112）；未做便携打包/长稳（C4）。

## 5. 独立复核与修订（reviewer-v35-c2）

- 初轮报告 `_analysis/m111_review_v35_c2.md`（95cbde6 vs 6bacc3e）：**0 Blocker / 4 Major / 6 Minor / 4 Nit**。
- **M1**：anchor 横向越出 work 时 tile_right/left 可整窗越出（720 组纯探针 283 组违例，均 anchor 不在 work）；已用 anchor∩work + 返回前 `_inside`/不压可见 anchor 校验，anchor 全外→tile_work/cascade；新增 5 组外置 anchor 断言 + 偏移 work + 负 gap/重复 id。**M1 闭环。**
- **M2**：隐藏 Tk 原 withdraw→canvas 1×1、yview 必到底（平凡断言）；已改 alpha=0 已映射并断言 canvas 实际 1017×655、content 1024×1449/1218×1739、xview/yview 初始与到底值（见 §3.1）。**M2 闭环。**
- **M3**：客户区 anchor 被报告/测试当外框，legacy 校验漏标题栏；已改 expand_client_anchor 保守外框+真实客户区测试/文档口径，重测真实 bounds 见 §3.2。**M3 闭环。**
- **M4**：滚动宿主 `<MouseWheel>` 与拨轮/参数值滚轮改值冲突；已让三处控件绑定返回 `"break"` + root 跳过控件 + 高精度步长，并加单测/静态绑定断言。**M4 闭环。**
- Minor/Nit 处理：m1 actual 口径改实测 canvas/root（已改）；m2 旧模式零影响（arrange/clamp 仅 `_responsive`，非响应式测试保持旧位置）；m3 cascade 文案不再称全部在界（已改，测试断言）；m4 legacy 严格整数/尺寸/anchor 在界/gap 负值（已改）；m5 CLI 无效参数运行时审计无 Tk/引擎/资产（已加，去脆 read_text）；m6 保存/恢复 Tk scaling（`_tk_scaling_before`，close 恢复；隐藏探针进程直接退出不触发 close，行为由代码审查+单测断言静态覆盖，未做关闭后同进程再测）；m7 重复 id（已拒）；m8 高精度滚轮（已修）；m9 320×240/cascade 口径（已改文案）；m10 review 报告已独立成文件。
- 未声称：CUA 真实滚轮/点击未成功（FOREGROUND_DENIED），不作为 C2 验证；真实 DPI 屏、跨多显示器、关闭后 scaling 实测不在本轮。

## 6. 收据

- 初轮提交：`95cbde6`（gate 670 passed/435.67s/四项474.1s/AV149/exit0；clean-clone collect670/2.63s、focused178/17.7s、fast44.4s、demo15.4s 全过；见 `m111_gate_v35_c2.txt`、`m111_clean_clone_c2_final.txt` 历史记录）——**被 reviewer 指出 4 Major，修订后收据见下**。
- **修订后提交**：`94b282e`（v35.0 Phase C2 复核修复；14 files changed +472/−145）。
- **修订后全量 gate**（HEAD `94b282e`，2026-12-20 02:48:25 本机）：`_analysis/m111_gate_v35_c2_final.txt`：**673 passed, 0 skipped, 1 warning in 351.74s**（pytest 352.9s；verify_all 19.1s；verify_lv 10.2s；consistency 1.3s；四项 **383.5s**；AV 噪声 149；wrapper exit 0）。
- **修订后辅助/无字体**（HEAD `94b282e`）：verify_evening / selfcheck / demo --fast 全 exit0（结论全部通过；`m111_verify_c2_final.txt` / `m111_selfcheck_c2_final.txt` / `m111_demo_c2_final.txt`）；无字体 **193 passed, 5 skipped in 16.80s** exit0（`m111_nofont_c2_final.txt`；22 UI focused + session 23 文件）。
- **修订后 clean-clone**（HEAD `94b282e`，02:49:13–02:50:23）：`_analysis/refs/clean_clone_c2_fix.zip` **10,520,665 B**；`_audit_cleanclone_c2_fix` +2 资产；**tracked 4058 / initial 4060**；collect **673（2.24s；exit0 2.8s）**；selfcheck 3.4s；focused（22 UI）**181 passed（18.4s）**；fast gate **34.1s**（verify_all 20.9 / verify_lv 11.5 / consistency 1.6；四项 34.0s；exit0）；demo --fast 11.8s；全 exit0（`m111_clean_clone_c2_fix_final.txt`）。
- **reviewer-v35-c2 addendum**（`_analysis/m111_review_v35_c2.md`）：**M1–M4 全部闭环，0 Blocker / 0 剩余 Major**；840 组纯几何探针 BAD 0；映射探针/expand/真实 bounds 算术一致；旧模式条件化/cascade 文案/legacy/CLI audit/scaling 恢复确认。余 5 条 Nit/Minor 不阻断：pack_region 重复 id 返回 None（plan 层 ValueError）、event_generate 未跑真实滚轮（C3 前台限制，已声明）、expand 固定 chrome 高 DPI 未验（已声明）、alpha=0 探针 sleep 固定可改轮询、口径小项。真实 SendInput 仍未验（m112 负结果）。
