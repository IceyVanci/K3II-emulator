# PENTAX K-3 II 模拟器 · 自主推进记录 v23.0（2026-12-19 凌晨场 → 02:25 续跑）

> 触发：2026-12-19 01:33 用户反馈（独立前/后拨轮 + 更多可调参数 + 参考 GFX 完成程度做长程规划）；02:23 追加指令（持续到 11:30、对标 GFX 的窗口显示功能）。
> 旧 goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`（v23.0）→ 02:24 edit 为新 objective（v23 收口 + v24+ 窗口显示至 11:30）→ rev2 → resume → rev3 armed。
> 基线：HEAD `8abbe25`（v22.0 收口；541 tests）；v23 代码/测试 未提交工作树；本记录时刻以 `Get-Date` 实测为准（见各条）。

## 时间线（本机 Asia/Shanghai，直接取自工具输出/日志）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 01:33 | 用户反馈触发 v23 规划 | 本轮对话 |
| 01:40:47 | 基线实测：HEAD `8abbe25` clean、collect 541、无 python 进程 | `Get-Date` 实测 |
| ~01:43 | 计划 v23.0 落盘；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398` 创建（active） | `docs/PENTAX-K3II-自主长程计划-v23.0-2026-12-19.md` |
| 01:44–02:04 | 子代理 `gfx-census` 只读普查 GFX100S v0.3.0 → `_analysis/m78_gfx_controls_census.md`（43,064 B / 240 行）；计划 §2 按实测校正（969 .kt / 16,397,737 B / 312,891 行、49 components、36 actions vs 手册 35、6 presets vs README 5 等） | m78；计划 §2 |
| 01:44–02:11 | 主实现 m79–m82：`HostParams` 16 项 / 5 组；`render_status/liveview` 动态、host 注记、LV 换算/防碰；`HostDials` 纯逻辑 + `RealStatusSource` 接线；TkApp 双拨轮 + `ttk.Notebook` 5 组 tab + 帮助/run_ui 文案；M82 E-Dial 模式默认表（8 模式）；测试扩到 47 focused / collect 549→552 | `_analysis/m79–m82*.md`（当时计数）；`k3ii/ui/hostparams.py`、`hostdials.py`、`realscreen.py`、`app.py` |
| 02:04–02:06 | **外部真实交互**（非我方脚本）：用户/桌面操作旧窗 → 切到 Live View，前拨轮 1/4000→1/250、后拨轮 F5.6→F8.0；CUA 只读截图观察两次（窗口 900×1165） | 截图存 `docs/images/k3ii-realscreen-window-v23-user-liveview.png`（sha256 `8155C3AD…`）；`frame_realscreen.png` sha256 `63481afa…` = `render_liveview({'shutter':'1/250','aperture':'F8.0'})` |
| 02:08–02:14 | focused 47 passed（realscreen 31 + hostparams 8 + hostdials 8）；无字体 42 passed/5 skipped；隐藏 Tk smoke 通过；生成 `docs/images/k3ii-v23-{status,liveview}-params.png` | 本轮实测 |
| 02:12 | 启动第一轮全量 gate；02:16 会话重置（新指令），该 job 输出丢失，不计入最终证据 | 无日志；见下一条重跑 |
| 02:23:05 | 会话恢复；`Get-Date` 实测 2026-12-19 02:23:05 zzz；旧窗已不在；goal 改新 objective rev2 → resume rev3（armed）；重写 v24.0 计划（02:25 起笔） | `Get-Date`；`docs/PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md` |
| 02:24:35–02:32:08 | 重跑 v23 全量 gate（552 tests，修前）：**552 passed, 0 skipped, 1 warning in 418.96 s**；四项 452.4 s（pytest 419.6 / verify_all 20.5 / verify_lv 11.1 / consistency 1.2）；**AV 148**；exit 0 | `_analysis/m83_gate_full_552.txt` |
| 02:24–02:31 | 子代理 `reviewer-v23` 独立复核：无 Blocker；M1 Major（拨轮目标=exposure_mode 时 turn 不套模式默认）；m1/m2/m3 Minor（单键重置 exposure_mode 不套 P 默认；仅改目标时全恢复早退不复位；轮心点击未做半径/y 判定）；若干 Nit；只写 `_analysis/m83_review_v23.md` | m83 review |
| 02:33–02:35 | 按复核修复：`HostDials.turn` 目标 exposure_mode changed 后 `apply_mode_defaults()`；`reset_host_param('exposure_mode')` 回套 P 默认；`reset_host_params()` 复位目标且仅目标变也返回 True；`dial_center_hit` (56,56)/r=20 + dy moved 判定；`LIVEVIEW_OVERRIDE_ORDER` 单源；Notebook fallback 销毁半成品；去恒真断言；补回归测试 → **hostdials 10 tests；focused 49 passed；无字体 44 passed/5 skipped；collect 554（源 def 540）** | 本轮实测；`test_ui_hostdials.py` 等 |
| 02:35–02:36 | 最新构建 Tk 窗口（800×1199）CUA 截图 `docs/images/k3ii-realscreen-window-v23.png`（sha256 `04A37518…`）；默认 frame sha `efca484d9370…`（与手工状态示例一致）；含『套用 E-Dial 模式默认』按钮、帮助末行、5 组 tab | 截图/实测 |
| 02:36:0x–02:43 | 终检第二轮全量 gate（554 tests）后台 job `pwsh-26823d181e45460f`（exit 0）→ 日志 `_analysis/m83_gate_full_554.txt`：**554 passed, 0 skipped, 1 warning in 384.70 s**（pytest 385.3 / verify_all 20.4 / verify_lv 11.0 / consistency 0.7）；四项 **417.4 s**；**AV 148** | `_analysis/m83_gate_full_554.txt` |

## 完成项（v23.0）

- **16 项 / 5 组宿主参数**：`hostparams.py`（纯 Python）：曝光 5、测光·对焦 2、色彩·效果 4、画质 3、驱动·闪光 2；`status_values/liveview_overrides/group_rows/reset_key` 等；默认渲染逐字节不变（status `efca…77fa` / LV `c174…2d59` / select `714b…83a8` / panel A·LV·C 相同）。
- **动态屏**：Status `exposure_mode`/`metering`/`focus`/`wb`/`wb_fine` 等读宿主值；LV `exposure_mode`/`wb`/`filter`/`format` + shutter/aperture/iso/ev 换算、长模式缩字号、LV WB 缩写、5 位 ISO 防撞、JPEG/RAW+ 字号；7 个无字段项仅在 changed 时顶部 host 注记（含无字体回退紧凑排版）；Info selection 底层跟随。
- **独立虚拟前/后拨轮**：`HostDials` 纯逻辑 + Tk Canvas/滚轮/横向拖动/轮心(命中半径 20)/±/目标 ◀▶ 循环 16 项+未指派/目标复位；读数/角度/状态栏/帮助；参数台与拨轮双向同步；独立 target 与值；默认 front→shutter / rear→aperture。
- **E-Dial 模式默认表（M82）**：8 模式（P/Sv/Tv/Av/TAv/M/B/X）前/后默认；参数台与拨轮目标转到 exposure_mode 都自动套；单键重置 exposure_mode 回 P 默认；`恢复手册示例` 同时复位目标（即使仅目标改过）；`套用 E-Dial 模式默认（按当前曝光模式）` 按钮；M 绿键/Program Line 等未做并写明。
- **窗口 UI**：`ttk.Notebook` 5 组 tabs（曝光/测光·对焦/色彩·效果/画质/驱动·闪光）、16 项 `−/+`/滚轮、全部恢复（16 项+目标）；拨轮区（112×112 两 Canvas + 目标/读数/按钮）；帮助 legend 更新（不可点+拨轮操作+E-Dial 一行）；run_ui docstring/help/mode 更新。
- **测试**：`test_ui_hostparams.py` 8、`test_ui_hostdials.py` 10、`test_ui_realscreen.py` 31（AST allowlist 加 hostdials）；collect **554**，源 def 540。

## 未做 / 边界（v23）

- 全部宿主演示示意值；不是固件/机内状态；不写检查点/镜像/引擎；Control Panel/Playback 仍手册示例；EV 条/图标不随 ev；屏幕弧线仍装饰不可点；机壳 `front.e_dial` 等未联动。
- 真鼠标自动点击：本窗口 02:04–02:06 外部真实交互为主要真输入证据（当时 v23 无 M82 按钮）；我方没有自动发送 CUA 系统点击（避免占用用户正在用的窗口）；最新构建验证是 CUA 只读截图 + 隐藏 Tk smoke + 接线单测。
- 未重跑 3× soak（未动引擎/镜像；v21 e67 3/3 仍是引擎稳定性证据）；AV 148 已知基线（unicorn TCG lazy-commit），未改引擎。
- 无 Tk 布局自动像素测试；通过截图/隐藏 Tk smoke/接线单测。

## 最终验证（详见收口）

- 全量 gate（554）：**554 passed, 0 skipped, 1 warning in 384.70 s**（pytest 385.3 / verify_all 20.4 / verify_lv 11.0 / consistency 0.7）；四项 **417.4 s**；**AV 148**；exit 0（`_analysis/m83_gate_full_554.txt`）。修前 552 门禁 **552 passed / 418.96 s / 452.4 s / AV 148**（`_analysis/m83_gate_full_552.txt`）。
- verify_evening / selfcheck / demo / doc audit / consistency / clean-clone：见 [收口 v23.0](PENTAX-K3II-收口-v23.0-2026-12-19.md)。
