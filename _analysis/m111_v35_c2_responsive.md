# m111 · v35.0 Phase C2：宿主窗口响应式（work-area fit / compact 滚动 / --ui-scale / 安全面板排布与位置 clamp）

> 2026-12-20 02:00 本机起；基线 `6bacc3e`（Phase C1 最终收据）。性质：宿主 Tk 窗口布局/缩放；不改固件/镜像/检查点/引擎，不改 PIL 示意屏像素（全屏 100% 下 screen/keys 像素仍同）；未发布。

## 1. 目标与范围

- 按计划 Phase C1 项与 m109 侦察：在 2560×1440@96DPI 本机（实际 work area 2560×1392，任务栏 48px）实现：
  1. 主窗按工作区 fit 并定位在工作区内；工作区不足/显式缩放时进入 compact：内容放入可纵向+横向滚动宿主，全部控件可达；
  2. 新增 `--ui-scale auto|0.75..2.0`（Tk scaling 真正生效，`auto` 跟随 DPI）；`--sim-workarea WxH` 在 `--realscreen` 下作为显式模拟工作区驱动真实窗口适配；
  3. 独立面板（float/body/controls）排布改用工作区；默认三面板在 2560×1392 用 2D 打包（右侧两列/上下组合）全部落在工作区内、不压主窗；小屏逐级降级到 tile_work/cascade；
  4. 自动整理关时恢复的保存位置 clamp 回当前工作区；
  5. 修复 reviewer-v35-c1 残余 N6/N7（resolve_ui_scale round docstring；Mapping/set/parse_sim 严格校验）。

## 2. 实现

- `k3ii/ui/viewport.py`（仍纯 stdlib）：
  - `plan_responsive(work_area, main_size, ui_scale, dpi_ratio, chrome, margin)`：返回 viewport_class/compact/effective_scale/apply_tk_scaling/fit_main/outer_size/position/work_area/design_main。full→左上留白 (8,8)；compact（仅工作区不足）→水平居中（1366→158，1024→8）；仅因缩放 compact 但工作区 full→保持左对齐 (8,8) 给右侧面板留空间。完整含窗框 16×40 与留白。
  - N6/N7：`resolve_ui_scale` docstring 明示 round(v,2)/NaN 文案；`_as_int_pair`/`normalize_work_area` 拒绝 Mapping（collections.abc）、set/frozenset；`parse_sim_workarea` 仅接受纯数字 `WxH`（拒绝 `1_366`/`+1366`）。
- `k3ii/ui/panel_layout.py`（新，纯几何；仅 itertools + viewport）：
  - `pack_region(items, avail_w, avail_h, gap)`：1–3 面板枚举排列×行型（stack/side-by-side/2+1/1+2），选面积最小→高度最小→稳定序；不重叠且不超可用区，否则 None。
  - `plan_panel_positions(anchor, items, work_area, gap=8, margin=4)`：tile_right（主窗右侧 2D 打包；默认三面板采用 float+controls 同行 1105×658 + body 在下 → 1105×973）→ tile_left → tile_work（整工作区打包，可能覆盖主窗，面板互不重叠）→ cascade_work（极小屏，全部 clamp 进工作区）。
  - `legacy_positions_valid` / `rect_overlap`。
- `k3ii/ui/app.py`：
  - `TkApp.__init__(..., ui_scale='auto', sim_workarea=None)`：`_responsive` 仅 main_size/sim/显式 scale 时启用；旧模式不变。root 创建后、`_build` 前 `_init_responsive_layout(background)`：读取 work_area（sim 时设 `root.work_area_override` 并把标题追加 `· 模拟工作区 W×H`）；调用 `plan_responsive`；若 `apply_tk_scaling` 则设 `tk scaling = 96/72*eff`；compact 时在 root 建 Canvas + 垂直/水平滚动条 + 内部 Frame（`self._parent=self._content`），8 个主窗口 widget 父级从 root 改用 `self._parent`（bar/screen/caption/keys/body/help/dials/params）；绑定 `<Configure>` 更新 scrollregion/内容宽度与 `<MouseWheel>` 纵向滚动。
  - geometry：带位置 `%dx%d+%d+%d`（full 1034×1293+8+8；compact 1366×672+158+8 等）。compact 启动状态栏 sticky 4s 显示「紧凑布局：窗口适应工作区，内容可滚动[；模拟工作区 W×H][；UI 缩放 x.xx]」；`_on_state` sticky 过期后恢复常规状态。
  - `arrange_panels`：读 `work_area_for_root`，旧 gap/margin 收紧与 `arrange_positions` 在工作区坐标运行；仅当 `legacy_positions_valid`（全部在工作区、互不重叠、不压主窗）才保留 legacy 几何；否则 `plan_panel_positions`；记录 `_panel_layout_mode`；非 legacy 状态栏提示「面板排布：小屏安全降级（mode；全部限制在工作区内）」。
  - `open_panel` 自动整理关恢复保存位置时 `clamp_point(..., work_area, margin=4)`；fake root 无屏方法时旧行为不变。
- `run_ui.py`：新增 `--ui-scale auto|0.75..2.0`；`--sim-workarea WxH` 在 `--ui-info` 与 `--realscreen` 下允许（其它模式 exit2）；无效 scale/sim 在启动引擎/读镜像前 exit2；`--ui-info` 透传 `--ui-scale` 返回 effective；realscreen 传 `ui_scale/sim_workarea` 给 TkApp；docstring/`--help` 更新。

## 3. 验证（实测）

### 3.1 纯函数 / 隐藏 Tk 测试

- 新 `tests/test_ui_panel_layout.py` 7 tests + `tests/test_ui_c2_responsive.py` 5 tests + `test_ui_viewport.py` 10 tests（含 N7 边界）；全仓 collect **670**（658+7+5）；源 def **656**（644+7+5）；22 UI focused 文件 **178 passed**；+session 17 = **195 passed in 15.05s**。
- `plan_responsive` 实测（dpi=1）：2560×1392→full/fit(1034,1293)/outer(1050,1333)/pos(8,8)；1366×728→compact/fit(1034,672)/outer(1050,712)/pos(158,8)；1024×768→compact/fit(992,712)/outer(1008,752)/pos(8,8)；2560×1392+1.25→class full/compact true/eff1.25/pos(8,8)；1366×728+1.5→compact/eff1.5/pos(158,8)。
- 隐藏 TkApp（真 Tk root withdraw；子进程隔离避免 Tcl 多根销毁问题）：
  - full（sim 2560×1392, auto）：compact False / `_parent is root` / 无滚动 / size 1034×1293 / pos 8,8 / geometry `1034x1293+8+8` / actual 1034×1293 / scaling≈1.333 / 标题含 `模拟工作区 2560×1392`。
  - compact（sim 1366×728, auto）：compact True / size 1034×672 / pos 158,8 / geometry `1034x672+158+8` / actual 1034×672 / scroll True；scrollregion 覆盖 content req (1276H)；yview_moveto(1) 后 yview[1]≥0.999；params_bottom≤content_req；状态含「紧凑布局」「模拟工作区 1366×728」；打开菜单后（page=menu）内容高度更新且仍在滚动区、可滚到底。
  - 1024×768：size 992×712 / pos 8,8 / geometry `992x712+8+8` / actual 992×712 / scroll 覆盖。
  - 1366×728 + scale 1.25：Tk scaling≈1.6663（=1.333×1.25）；content req H 1449；scrollregion 覆盖；yview bottom；状态含「UI 缩放 1.25x」。scale 1.5：scaling≈1.998；content req H 1739；可滚到底；状态含「UI 缩放 1.50x」。
  - sim2560×1392 + scale1.25：compact True（因缩放）、size 1034×1293、pos 8,8、scroll；content req H 1449 > 1293，滚动可达底部。
- 面板排布纯/接线测试：真实锚点 (8,8,1036,1325)+work(0,0,2560,1392) → mode tile_right，float+controls 同一 y、body 在下，各窗在工作区留白内、不压主窗、不互叠；1400×1000 场景→tile_work；1366×728→cascade_work 且每窗在工作区内；旧 2560×1440 全屏场景→legacy（旧 fake 测试保持）；保存位置 (-500,999) 在 1366×728 恢复为 (4,284)；fake 无屏方法保持旧位置。

### 3.2 真实可见窗口（CUA 只读，本机 2560×1440/任务栏 48px → work 2560×1392）

- **全屏 100% + 四窗**（`run_ui.py --realscreen --float-monitor --body-window --controls-window --ui-theme origin`；截图归档 `docs/images/k3ii-v35-c2-full-main.png`、`k3ii-v35-c2-full-controls.png`）：
  - 实际 bounds：main **(15,8,1036×1325)**（右1051/底1333≤1392；旧 WM 位置约293,108/底1433 会入任务栏，本轮按工作区定位到 8,8）；float **(1060,39,515×440)**；controls **(1578,39,587×658)**；body **(1060,700,790×312)**。全部在 work 2560×1392 内、互不重叠；面板与主窗右缘 gap≥9；浮屏右缘1575 < controls 左1578（3px）；body y700 > 同行下缘697（3px）。
  - 截图目视：主窗完整显示屏幕/标注/13 键/按键说明（P2 新图例）/拨轮/参数台，无裁切；控制窗完整；无 CUA 系统点击（仅窗口级只读截图；符合 C2 范围，真实输入在 C3）。
- **紧凑 125% 模拟**（`--realscreen --sim-workarea 1366x728 --ui-scale 1.25 --ui-theme origin`；截图 `docs/images/k3ii-v35-c2-compact-1366x728-s125.png`）：实际 bounds **(165,8,1036×704)**，全部落在模拟工作区 1366×728 内；标题 `… · 模拟工作区 1366×728`；状态栏可见「紧凑布局：窗口适应工作区，内容可滚动；模拟工作区 1366×728；UI 缩放 1.25x」；125% 字体明显放大，右侧/底部滚动条可见，首屏显示到按键说明中部，其余可滚动。
- 未做/未声称：CUA 滚动操作尝试返回 `FOREGROUND_REQUIRED`，未激活前台/未重试；滚动可达性由隐藏 Tk 自动化断言（yview/moveto/scrollregion/params_bottom）与可见窗口滚动条存在证明；未假装 CUA 真实滚轮/点击已验证。真实 125%/150% DPI 显示器不可得，`--ui-scale` 是 Tk scaling 模拟并已在标题/状态/文档标注；未测真实 OS 位图缩放。

## 4. 诚实边界 / 未做

- C2 只改宿主 Tk 窗口/字体/滚动/面板位置；不改固件/镜像/检查点/引擎，不改 PIL 示意屏像素；full 100% 下主窗内容截图与旧一致（只是主窗位置改为工作区左上留白，面板由单列底部贴任务栏改为工作区 2D 打包）。
- 真实 125/150% DPI 屏/多显示器/多任务栏位置未本机验证（本机 96DPI 单屏 2560×1440）；`--sim-workarea` 与 `--ui-scale` 是显式模拟（标题/状态/JSON simulated true）。
- compact 下 150% 内容宽 1218 > 可用宽约 1017，需要水平滚动条；鼠标滚轮只接纵向滚动，横向可用滚动条拖动；未加 Shift+滚轮/触摸板手势。
- 极小屏 1366×728 四窗面积不足：主窗几乎占满工作区；若同时打开三面板会走 tile_work/cascade（面板在工作区内但可能覆盖主窗/彼此），状态栏提示安全降级；不能假装四窗无叠。
- C2 尚未做真实 SendInput/UIA 输入（C3）、便携打包（C4）与长稳 soak（C4）。

## 5. 问题与调整


- 隐藏多 TkApp 同进程销毁触发 `invalid command _drain`/`Tcl_AsyncDelete: async handler deleted by the wrong thread`；改为每个隐藏 Tk 场景独立子进程（probe 通过 os._exit 结束），稳定复现测试。
- 初版 plan_responsive 对所有 compact 居中；发现 2560×1392+显式1.25 缩放时居中会把右侧面板空间挤掉 → 仅工作区不足时居中，仅缩放 compact 保持左对齐。
- 单测期望修正：pack_region 1px 边界用 1104/1105×973；controls 高 658 在工作区 800×600 时 y 贴顶 0；legacy 合法样本控制在 1440 内；均按实际几何，不是放宽产品。

## 6. 收据（最终 gate 后回填）

- 提交：待填（C2_COMMIT）。
- 全量 gate：待填（`_analysis/m111_gate_v35_c2.txt`）。
- 辅助/无字体：待填（预期无字体 190 passed,5 skipped = 178+17? 以实跑为准）。
- clean-clone：待填（`_analysis/m111_clean_clone_v35_c2.txt`）。
- 独立复核 reviewer-v35-c2：待填。
