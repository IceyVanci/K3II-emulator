# PENTAX K-3 II 固件模拟器 · 当前入口 v23.0（2026-12-19 凌晨场 · 独立虚拟前/后拨轮 + 16 项可调参数）

> **最新入口**（优先于 [v22.0 入口-2026-12-18](PENTAX-K3II-当前入口-v22.0-2026-12-18.md)、[v21.0 入口-2026-12-18](PENTAX-K3II-当前入口-v21.0-2026-12-18.md)、[v20.0 入口-2026-12-18](PENTAX-K3II-当前入口-2026-12-18.md) 与更早）。
> 触发：用户 2026-12-18 20:21 反馈“窗口按键说明不足/缺参数调节/按键波轮还不够”→ v22.0；用户 2026-12-19 **01:33** 追加反馈：**“增加独立的虚拟前/后拨轮控件需要更多可调参数，参考GFX项目的完成程度，进行长程任务规划”**。
> 02:23 新指令：继续自主推进，当前阶段性目标=**对标 GFX 的窗口显示功能**（不做图像后处理等复杂流程），持续到本机 11:30；v24.0 计划见 [自主长程计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)。
> goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`（v23.0）；计划：[v23.0 长程计划](PENTAX-K3II-自主长程计划-v23.0-2026-12-19.md)；收口：[收口 v23.0](PENTAX-K3II-收口-v23.0-2026-12-19.md)；记录：[自主推进 v23.0](PENTAX-K3II-自主推进-v23.0-2026-12-19.md)。

## 0. 现在是什么（测试 **554 项**）

- 在 v22.0（541 tests，4 参数）基础上：**宿主参数扩为 16 项 / 5 组**（曝光 5、测光·对焦 2、色彩·效果 4、画质 3、驱动·闪光 2）；**独立虚拟前/后拨轮**（各自目标/读数/指针；滚轮、横向拖动、轮心点击重置、−/+、目标 ◀▶ 循环 16 项+未指派）；**E-Dial 默认表**：曝光模式 P/Sv/Tv/Av/TAv/M/B/X 的前/后默认目标自动套用（宿主简化；M 绿键/Program Line 未做）。
- **诚实边界**：全部是**宿主演示**示意值/宿主 PIL 重绘，**不是固件/机内状态**、不写入检查点/镜像/引擎；Control Panel/Playback 仍各自手册示例；屏幕弧线仍是手册装饰不可点；固定屏图元仍近似，不是像素级复刻。未调整时默认渲染逐字节不变。
- **当前代码/测试**：HEAD `git log -1` = v23 提交（父 `8abbe25` v22.0）；collect **554**（源 def 540）；全量 gate **554 passed, 0 skipped, 1 warning in 384.70 s**（四项 417.4 s；AV 148）。
- 之后的工作转入 **v24.0+ 对标 GFX 的窗口显示功能**（独立窗口/面板、主题/控制中心等）；v23 的 Stage 1 成果保留。

## 1. 窗口里怎么用（`python run_ui.py --realscreen`）

1. 打开约 800×1199 的 Tk 窗口：上方工具栏 → 屏幕（480×320 手册近似 Status 等）→ caption → 11 键条 → **按键说明** → **虚拟前/后拨轮** → **参数调节（5 组 tabs）**。
2. **拨轮**：`目标 ◀ [参数名] ▶` 循环 16 项参数 + `（未指派）`；用滚轮、横向拖动（每 16 px 一格）或 `−`/`+` 转；**在轮心（半径 20 的圆）轻点** = 把该拨轮所控参数重置为手册示例（外环/纵向拖动不算）。默认：前→快门速度、后→光圈。
3. **E-Dial 模式默认**：在参数台『曝光 (5)』改 `曝光模式`（P→Sv→Tv→Av→TAv→M→B→X），或在拨轮目标指向 `曝光模式` 时转它：前/后目标自动套用该模式默认（Sv 后→ISO；Tv 前→快门；Av 后→光圈；TAv/M → 前快门/后光圈；B/X → 后光圈；未指派显示 `—`）。`套用 E-Dial 模式默认（按当前曝光模式）` 按钮可随时重套；`拨轮目标复位` 回静态默认前快门/后光圈；`恢复手册示例（全部 16 项）` 复位 16 项值 + 拨轮目标。
4. **参数台**：5 个 tab（曝光 / 测光·对焦 / 色彩·效果 / 画质 / 驱动·闪光）；每项 `−`/`+` 或值上滚轮；changed 橙色；`恢复手册示例（全部 16 项）`。
5. **屏幕反馈**（只改宿主示意）：Status 左上曝光模式、快门/光圈/ISO/EV、测光、对焦方式、白平衡、白平衡微调；Live View 顶/底 `exposure_mode/wb/filter/format/shutter/aperture/iso/ev`（长模式/长白平衡缩写、5 位 ISO 不压 ISO AUTO、JPEG/RAW+ 缩字）；Info selection 底层跟随。7 个无独立字段的项（自定义影像、数字滤镜/HDR、文件格式、JPEG 像素、JPEG 品质、驱动模式、闪光模式）在 Status 顶栏画 `host demo …` 注记（仅在 changed 时）；其中 `filter`/`format` 同时改 Live View 文本。
6. 帮助框每页自动刷新；『按键说明 · …』含拨轮/参数台/E-Dial 行。

## 2. 验证要点（详见收口）

- focused：`test_ui_realscreen.py` 31 + `test_ui_hostparams.py` 8 + `test_ui_hostdials.py` 10 = **49 passed**；无字体 **44 passed, 5 skipped**（同一组字体格式守卫）；collect **554**（源 def 540）。
- 默认渲染：v22→v23 逐字节不变（status `efca484d9370…77fa` / LV `c17401466729…2d59` / select `714bd8c72b58…83a8` / panel A·LV·C 相同；正常 Windows 字体下 hash 断言，无字体只做同代码相等）。
- 独立复核 `reviewer-v23`（`_analysis/m83_review_v23.md`）：无 Blocker；M1 + m1/m2/m3 已修复并补回归；Nit 修复/说明。
- 全量 gate **554 passed, 0 skipped, 1 warning / 384.70 s**；四项 **417.4 s**（pytest 385.3 / verify_all 20.4 / verify_lv 11.0 / consistency 0.7）；**AV 148**；exit 0（`_analysis/m83_gate_full_554.txt`）。修前 552 门禁也保留（`_analysis/m83_gate_full_552.txt`）。
- verify_evening / selfcheck / demo --fast / clean-clone：见 [收口 v23.0](PENTAX-K3II-收口-v23.0-2026-12-19.md)（clean-clone 等在其执行后填）。
- 截图：`docs/images/k3ii-realscreen-window-v23.png`（最新构建 800×1199，sha `04A37518…`）；外部真实交互截图 `docs/images/k3ii-realscreen-window-v23-user-liveview.png`（02:04–02:06 用户/桌面操作：LIVE + 1/250 + F8.0，非我方输入；`frame_realscreen.png` sha `63481afa…` 与 `render_liveview({'shutter':'1/250','aperture':'F8.0'})` 完全一致）；改动前后预览 `docs/images/k3ii-v23-status-params.png`、`k3ii-v23-liveview-params.png`。

## 3. 文档地图

- v23：本入口、[收口 v23.0](PENTAX-K3II-收口-v23.0-2026-12-19.md)、[记录 v23.0](PENTAX-K3II-自主推进-v23.0-2026-12-19.md)、[计划 v23.0](PENTAX-K3II-自主长程计划-v23.0-2026-12-19.md)；报告 `_analysis/m78_gfx_controls_census.md`、`m79_hostparams_v2.md`、`m80_hostdials.md`、`m81_ui_groups_help.md`、`m82_edial_mode_defaults.md`、`m83_review_v23.md`、`m83_clean_clone_v23_final.md`。
- 新阶段：[自主长程计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)（02:25 → 11:30 · 对标 GFX 的窗口显示功能）。
- 上一轮：[v22 收口](PENTAX-K3II-收口-v22.0-2026-12-18.md)、[v22 入口](PENTAX-K3II-当前入口-v22.0-2026-12-18.md)、[v21 收口](PENTAX-K3II-收口-v21.0-2026-12-18.md)。
