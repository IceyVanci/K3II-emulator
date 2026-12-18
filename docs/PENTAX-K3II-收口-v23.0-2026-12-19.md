# PENTAX K-3 II 固件模拟器 · 收口 v23.0（2026-12-19 凌晨场 · 独立虚拟前/后拨轮 + 16 项可调参数）

> 触发：用户 2026-12-18 20:21 反馈参数/按键/波轮不够 → v22.0；2026-12-19 **01:33** 用户追加：**“增加独立的虚拟前/后拨轮控件需要更多可调参数，参考GFX项目的完成程度，进行长程任务规划”**。
> 02:23 用户新指令：继续推进，当前阶段性目标=**对标 GFX 的窗口显示功能**（暂不做图像后处理等复杂流程），自主推进到本机 **11:30**；本收口为 v23.0 阶段（旧 goal 编辑为 v23 收口 + v24+ 窗口显示至 11:30，rev 3 armed）。
> 基线：HEAD `8abbe25`（v22.0 收口；541 tests）；v23 提交见 `git log -1`（父 `8abbe25`）；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`。
> 入口：[当前入口 v23.0](PENTAX-K3II-当前入口-v23.0-2026-12-19.md)；记录：[自主推进 v23.0](PENTAX-K3II-自主推进-v23.0-2026-12-19.md)；计划：[计划 v23.0](PENTAX-K3II-自主长程计划-v23.0-2026-12-19.md) / [计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)；报告 `_analysis/m78–m83`。
> 上一轮：[收口 v22.0](PENTAX-K3II-收口-v22.0-2026-12-18.md)。

## 0. 一句话

按用户 01:33 反馈，把 v22 的 4 参数/`−+` 台升级为 **16 项 / 5 组宿主参数 + 独立虚拟前/后拨轮 + 曝光模式 E-Dial 默认表（宿主简化）**：两只拨轮各自有目标/读数/指针，可滚轮、横向拖动、轮心点击（半径 20）重置、`−+`、目标 ◀▶ 循环 16 项+未指派；参数台用 5 个 Notebook tab；Status/Live View/Info selection 随动；7 个无独立字段项仅在 changed 时加 `host demo` 注记；**默认渲染逐字节不变**。全部是宿主演示示意值，不是固件/机内状态。测试 541→**554**；全量 **554 passed, 0 skipped**。

## 1. 交付

### 1.1 16 项 / 5 组宿主参数（m79）
- `k3ii/ui/hostparams.py`（纯 Python）：`PARAM_GROUPS` 5 组：曝光 5（exposure_mode P/Sv/Tv/Av/TAv/M/B/X、shutter、aperture、iso、ev）；测光·对焦 2（metering MULTI/CENTER/SPOT、focus AF.S/AF.C/MF）；色彩·效果 4（wb 18 值、wb_fine 7 值、custom_image 11 值、filter HDR AUTO/1/2/3/OFF）；画质 3（format RAW/JPEG/RAW+、jpeg_pixels 24M/14M/6M/2M、jpeg_quality BEST/BETTER/GOOD）；驱动·闪光 2（drive_mode 11 值、flash_mode 6 值）。
- `HostParams`：`step`（clamp）、`reset_key`、`reset`、`changed_keys`、`status_values`（16 键）、`liveview_overrides`（`LIVEVIEW_OVERRIDE_ORDER` 单源：exposure_mode/shutter/aperture/iso/ev/wb/filter/format；aperture 去空格、ev 补 EV）、`rows/group_rows`。`STANDBY_EXAMPLE`/`LIVEVIEW_EXAMPLE` 原文未改。
- `k3ii/ui/realscreen.py`：`render_status/liveview/info_select` 读 16 项默认+values；`_host_note_text/_draw_host_note/_wrap_host_note` 仅对 7 项 changed 画顶栏 `host demo` 注记（正常字体 ` · ` 折行，最多 3 行；无字体回退用紧凑空格 ≤3 行）；LV 长 mode 缩字号、`LIVEVIEW_WB_SHORT`、非默认 format 10pt、5 位 ISO 推 ISO AUTO 标签；Control Panel/Playback 仍手册示例。

### 1.2 独立虚拟前/后拨轮（m80）
- `k3ii/ui/hostdials.py`（新，纯逻辑）：`DIAL_ORDER=('front','rear')`、默认目标 front→shutter/rear→aperture、`TARGET_CYCLE=16参数+None`；`HostDials` 的 `target/target_label/assign/cycle_target/turn/reset_value/reset_target(s)/apply_mode_defaults/rows`；`dial_angle`（135°→405° 指针）；`DIAL_CENTER=(56,56)`、`DIAL_CENTER_HIT_RADIUS=20`、`dial_center_hit`。
- `RealStatusSource`：`host_dials`；`host_dial_rows/turn_host_dial/cycle_host_dial_target/assign_host_dial/reset_host_dial_target(s)/reset_host_dial_value/apply_host_dial_mode_defaults`；`info.host_dial_targets`；`adjust_host_param('exposure_mode')` 与 `HostDials.turn(target=exposure_mode)` 均自动套模式默认；`reset_host_param('exposure_mode')` 回 P 默认；`reset_host_params()` 同时复位目标（即使仅目标改过也返回 True）。
- `k3ii/ui/app.py`：拨轮区（两只 112×112 Canvas：外环+11 刻度+指针+中心前后；目标 ◀▶；值 −/+；提示）；`<MouseWheel>`、横向拖动每 16 px 一格、轮心圆内点击重置（外环/纵向拖动不算）、`−+`、目标循环、`套用 E-Dial 模式默认（按当前曝光模式）`、`拨轮目标复位`；状态栏反馈；与参数台双向同步；`_on_capture` 刷新。

### 1.3 E-Dial 模式默认表（m82，原拉伸项已做）
- `MODE_DIAL_DEFAULTS`（手册 A4 E-Dial Programming 的 Q/R 默认列，宿主简化）：P 前快门/后光圈；Sv 前未指派/后 ISO；Tv 前快门/后未指派；Av 前未指派/后光圈；TAv/M 前快门/后光圈；B/X 前未指派/后光圈。M 绿键、Program Shift/Program Line/Return to G mode 语义未做（文档/帮助写明）。
- 暴露 8 模式 `exposure_mode` 参数；模式切换自动/按钮重套/单键/全恢复钩子一致（见复核修复）。

### 1.4 参数台与帮助/入口文案（m81）
- `app.py` `_build_params`：`ttk.Notebook` 5 组 tabs（组名+数量）、每项 label/−/value/+/滚轮、值 changed 橙色；底部 `恢复手册示例（全部 16 项）`；`ttk` 构建失败时销毁半成品并平铺 fallback。
- `realscreen.REALSCREEN_KEY_LEGEND`/`key_help_text`：拨轮操作/E-Dial 默认行；保留 11 键/不可点/参数调节等旧断言。`run_ui.py` docstring、`--realscreen` help、启动 mode 行更新为 v23。
- `docs/images/`：`k3ii-realscreen-window-v23.png`（最新构建 800×1199，sha256 `04A3751808F49491D2ACF2AF65F8F2E6DA0187C9FA7F4A782BFCF94E8383836D`）；`k3ii-realscreen-window-v23-user-liveview.png`（外部真实交互截图，900×1165，sha256 `8155C3AD…`）；`k3ii-v23-status-params.png`（全 16 项 changed + 注记）、`k3ii-v23-liveview-params.png`。

### 1.5 测试
- `tests/test_ui_hostparams.py`（8 tests）：目录/组/默认/行；步进/clamp/全 16+LV 映射；默认 hash 不变（v22→v23；字体存在时断言）；16 项逐项可见变化；host 注记；RealStatusSource；帮助；TkApp 参数台→拨轮同步。
- `tests/test_ui_hostdials.py`（10 tests）：默认/独立 turn/clamp；target 循环/None/reset；reset_value/角度/轮心命中；E-Dial 默认表；RealStatusSource 模式自动；TkApp turn/wheel/target/reset；drag/轮心/外环/纵向；`turn(exposure_mode)` 套默认；reset_hooks。
- `tests/test_ui_realscreen.py`：保持 31 tests；AST 白名单新增 `hostdials`（纯逻辑，仅 import hostparams）。
- **collect 554（源 def 540）**；focused **49 passed**（realscreen 31 + hostparams 8 + hostdials 10）；无字体 **44 passed, 5 skipped**（同 5 个字体格式 skip）。

## 2. 最终验证

| 项 | 结果 | 证据 |
|---|---|---|
| 全量 gate（终检 554） | **554 passed, 0 skipped, 1 warning in 384.70 s**；pytest 385.3 s / verify_all 20.4 s / verify_lv 11.0 s / consistency 0.7 s；四项 **417.4 s**；**AV 148 行**；exit 0 | `_analysis/m83_gate_full_554.txt` |
| 全量 gate（复核修复前 552） | **552 passed, 0 skipped, 1 warning in 418.96 s**；四项 452.4 s；AV 148；exit 0 | `_analysis/m83_gate_full_552.txt` |
| focused / 无字体 | 49 passed（31+8+10）；无字体 44 passed, 5 skipped；collect 554（源 def 540） | 本轮实测 |
| 默认渲染 | status `efca484d9370…77fa`、LV `c17401466729…2d59`、select `714bd8c72b58…83a8`、panel A·LV·C 同 v22（`e0759a4e8bcd…` / `dcf0486b6de0…` / `acf18b8f0e38…`） | 测试断言 + hash 实测 |
| 复核 | `reviewer-v23` 只读复核：无 Blocker；M1 Major + m1/m2/m3 Minor 全部修复并补回归；Nit n1/n2/n3 修复，n4（滚轮仅 Canvas/数值 Label）/n6（外部截图措辞）记录不改/已改 | `_analysis/m83_review_v23.md`；修复见 m80/m82/推进 |
| 隐藏 Tk smoke | `_HiddenTk` withdraw root：5 tabs、16 参数标签、2 Canvas 各 16 图元；切 exposure_mode→拨轮目标/读数/未指派正确；reset 回 P 默认 | 推进/本轮实测 |
| True window 截图 | CUA 只读截图 800×1199：双拨轮、5 组 tabs、帮助末行、E-Dial 按钮齐全可见；默认 frame hash `efca484d9370…` | `docs/images/k3ii-realscreen-window-v23.png` |
| 外部真实交互（非我方输入） | 02:04–02:06 用户/桌面操作旧 v23 窗：切 Live View、1/250、F8.0；`frame_realscreen.png` sha `63481afa4517df9882053a75765331549c447299fe3dfecb3519c349031d9a2b` = `render_liveview({'shutter':'1/250','aperture':'F8.0'})` | m80；`docs/images/k3ii-realscreen-window-v23-user-liveview.png` |
| verify_evening | **exit 0 / 全部通过**（9 段 16 项 OK；最终结果 02:45:32 本机）；含 pytest 子集/consistency/--core2/--core2-fatal/--core2-diag/--selfcheck/E49/--core2-svc-fw/E54 | `_analysis/m83_verify_evening.txt` |
| selfcheck / demo | `--selfcheck` exit 0、**自检结果：全部通过**（4 源 OK；字形缓存/图集行）；`run_demo.py --fast` exit 0 | `_analysis/m83_selfcheck.txt`、`m83_demo_fast.txt` |
| 文档门禁 | doc audit **162/162/0**；consistency 一致（v23 入口/README=554） | 收口后复跑 |
| clean-clone | HEAD `aeb9b14`：**3906 = tracked 3904 + 2**；collect 554；selfcheck 全部通过（exit 0）；focused **64 passed**（exit 0，4.9 s）；`--fast` **33.0 s** 四项 OK（pytest SKIP）；demo `--fast` exit 0；clone 副本在 `F:\gfx100s-emulator\_audit_cleanclone_v23_final` | `_analysis/m83_clean_clone_v23_final.md` |

## 3. 独立复核与修复（reviewer-v23 → lead）

| 发现 | 严重度 | 处置 |
|---|---|---|
| M1：拨轮目标=exposure_mode 时 `turn` 不套 E-Dial 模式默认（与帮助/m82 文案冲突） | Major | 已修：`HostDials.turn` changed 后若 k==exposure_mode 调 `apply_mode_defaults()`；新增 `test_host_dial_target_exposure_mode_applies_defaults_on_turn`、`test_realstatus_turn_dial_on_exposure_mode_and_reset_hooks`；m82/m80 更新。 |
| m1：`reset_host_param('exposure_mode')` 不回套 P 默认 | Minor | 已修：realscreen.reset_host_param 在 exposure_mode changed 后 `apply_mode_defaults('P')`；测试覆盖。 |
| m2：仅改过拨轮目标时 `reset_host_params()` 早退 False 且不复位 | Minor | 已修：先 reset 参数（若有）+ `apply_mode_defaults('P')`，返回任一变化；测试覆盖。 |
| m3：轮心重置没有半径/y 判定，外环/纵向也重置 | Minor | 已修：`dial_center_hit(x,y)`（中心 56,56，r=20）+ drag 记 y、纵向移动置 moved；测试覆盖外环/外圆/纵向/轻微抖动。 |
| n1：LIVEVIEW_SHARED 与实现硬编码可漂移 | Nit | 已修：`LIVEVIEW_OVERRIDE_ORDER` 单源派生 + 测试顺序。 |
| n2：`assert hp.rows()==hp.rows()` 恒真 | Nit | 已删，改行键集合/字段断言。 |
| n3：Notebook try 包全流程，失败残留半成品 | Nit | 已修：except 中先 `nb.destroy()` 再平铺 fallback。 |
| n4：滚轮只绑 Canvas/数值 Label | Nit | 保持；滚轮在数值/轮盘上有效（目标/按钮不滚）；属于可接受 UX，未声称全区域滚轮。 |
| n6：m80 把外部用户操作写“CUA 截图”易误读 | Nit | 已改措辞：CUA 只读窗口截图观察；外部真实交互≠我方自动 CUA 实点。 |

复核核对：16 项/5 组/默认/552 收集等与源码一致；独立实测 `test_ui_hostparams + test_ui_hostdials` 16 passed；默认 4 屏 hash 与 m59/m73/m76 一致；未发现把宿主演示写成固件或“达到 GFX”的 overclaim。复核自身未跑全量/verify/clean-clone，由本轮末段补齐。

## 4. 诚实边界 / 未做

1. **宿主演示**：16 项值、拨轮、E-Dial 默认表都只是窗口 PIL/Tk 示意；不是固件/机内状态，不写入检查点/镜像/引擎；未重开已结案逆向；不改基线。
2. **屏上范围**：只 Status/Live View HUD/Info selection 底层跟随；Control Panel A/LV/C 与 Playback 仍各自手册示例（Control Panel 尚未动态化）；EV 条/图标/箭头不随 ev 移动；`filter`/`format` 以外的 7 项无独立字段项只在 Status 画 `host demo` 注记。
3. **不是完整 E-Dial Programming**：只做 8 模式 Q/R 默认表；M 绿键、Reset/ISO AUTO、Return to G Mode、Program Shift、Program Line、程序线行为均未做；模式名/缩写为手册语义的宿主简化；拨轮可指派到任意 16 参数比手册 8 个 e-dial 功能宽（m80 明写）。
4. **交互边界**：屏幕上的弧线/拨盘仍手册装饰不可点；机壳 `front.e_dial`/`top.rear_dial` 未联动；未做真机拨轮按下/组合键锁/手柄/键盘绑定。
5. **真输入**：本轮唯一真输入证据是 02:04–02:06 **外部**用户/桌面对旧 v23 窗的交互（非我方自动 CUA 点击）；我方未在用户使用的窗口上发系统点击；最新构建的验证为 CUA 只读截图 + 隐藏 Tk smoke + 接线单测。Tk 布局无自动像素测试。
6. **未重跑 soak**：未改引擎/镜像/固件；v21 e67 3/3 仍是引擎稳定性证据；AV 148 仍是已知基线（unicorn 2.1.4 TCG lazy-commit；见 v21 报告）。
7. **之后**：v24.0+「对标 GFX 的窗口显示功能」按 [计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md) 继续到 11:30，不含图像后处理/光学/音频。

## 5. 文件地图

- 入口/记录/计划：`docs/PENTAX-K3II-当前入口-v23.0-2026-12-19.md`、`docs/PENTAX-K3II-自主推进-v23.0-2026-12-19.md`、`docs/PENTAX-K3II-自主长程计划-v23.0-2026-12-19.md`、`docs/PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md`。
- 报告：`_analysis/m78_gfx_controls_census.md`、`m79_hostparams_v2.md`、`m80_hostdials.md`、`m81_ui_groups_help.md`、`m82_edial_mode_defaults.md`、`m83_review_v23.md`、`m83_clean_clone_v23_final.md`。
- 日志/截图：`_analysis/m83_gate_full_554.txt`、`m83_gate_full_552.txt`、`m83_verify_evening.txt`、`m83_selfcheck.txt`、`m83_demo_fast.txt`；`docs/images/k3ii-realscreen-window-v23.png`、`...-user-liveview.png`、`k3ii-v23-status-params.png`、`k3ii-v23-liveview-params.png`。
- 代码：`k3ii/ui/hostparams.py`、`k3ii/ui/hostdials.py`（新）、`k3ii/ui/realscreen.py`、`k3ii/ui/app.py`、`run_ui.py`；测试 `tests/test_ui_hostparams.py`、`tests/test_ui_hostdials.py`（新）、`tests/test_ui_realscreen.py`。
