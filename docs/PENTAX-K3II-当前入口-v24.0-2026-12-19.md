# PENTAX K-3 II 固件模拟器 · 当前入口 v24.0（2026-12-19 凌晨场 · GFX 对标窗口显示：独立浮动屏幕窗 + 机身窗）

> **最新入口**（优先于 [v23.0 入口](PENTAX-K3II-当前入口-v23.0-2026-12-19.md)、[v22.0 入口](PENTAX-K3II-当前入口-v22.0-2026-12-18.md)、更早）。
> 触发：用户 2026-12-19 02:23 指令：『根据方案继续推进…当前阶段性目标是要实现对标GFX的窗口显示功能单独功能，暂时不需要实现更复杂的例如图片后处理等流程…准确获取本机当前时间，在11:30之前自主推进…到达指定时间之后再收尾总结，不要在11:30之前自动停止』。
> 计划：[自主长程计划 v24.0（02:25→11:30）](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)；记录：[自主推进 v24.0](PENTAX-K3II-自主推进-v24.0-2026-12-19.md)；收口：[收口 v24.0](PENTAX-K3II-收口-v24.0-2026-12-19.md)；实现报告：`_analysis/m84_m86_window_display.md`。上一轮：[v23.0 收口](PENTAX-K3II-收口-v23.0-2026-12-19.md)（代码 `aeb9b14`；clean-clone 报告 `21776c3`；554 tests）。

## 0. 现在是什么（测试 **572 项**）

- 在 v23.0 主窗（480×320 手册近似屏 + 11 键 + 常驻按键说明 + 独立前/后虚拟拨轮 + 16 项/5 组宿主参数）之上，v24.0 增加 **GFX 对标窗口显示基础**：
  1. **独立窗口机制**（`window_layout.py` 纯逻辑 + TkApp 面板管理）：`float` / `body` / `controls` 三只面板状态（open/Pin/scale）、`arrange_positions`（右列→左列→下方→兜底）、主窗 `<Configure>` 160 ms 防抖跟随、主窗关闭时销毁面板；
  2. **浮动屏幕/EVF 镜像窗**（`FloatMonitorPanel`）：独立 Toplevel，镜像主窗当前宿主示意屏；1×/2× 整数最近邻放大、**Pin 置顶**、抓一帧、隐藏可重开、跟随抓帧/换页/调参；
  3. **机身窗**（`BodyPanel`）：独立 Toplevel，三面矢量机体（正/背/顶；dark/studio 主题）+ 屏/EVF/肩屏宿主镜像；点击只映射已证实 `back.menu→MENU`、`back.af→AF`、`front.release→S1`，其余显示未映射。
- **入口**：`python run_ui.py --realscreen --float-monitor --body-window`（任一/两者/都不加皆可）；主窗工具栏新增 `浮动屏幕`、`机身窗` 按钮。
- **诚实边界**：面板/窗口是**宿主 Tk 显示功能**；镜像/机体/肩屏是宿主 PIL 矢量示意/占位（2× 只是整数放大），**不是固件像素、不是真取景、不是实拍**；不写检查点/镜像/引擎；未做图像后处理/光学/音频/六面/主题包。三面非六面；`controls` 控制窗在 v24 预留、v25 再做。
- 全量验证/clean-clone 与后续 v25/v26 进展见 [推进记录 v24.0](PENTAX-K3II-自主推进-v24.0-2026-12-19.md) 与 [计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)。

## 1. 窗口怎么用（本机 2560×1440）

1. `python run_ui.py --realscreen` → 主窗（918×1199，含工具栏 `浮动屏幕`/`机身窗`）。
2. 点 `浮动屏幕`（或 `--float-monitor`）：右侧开独立浮动窗（1× 约 480×370 内容 + 标题栏）；`置顶 Pin` 切换 `-topmost`；`缩放` 切 1×/2×（2× 画布 960×640，换位置由排布重算）；`抓一帧` 调主窗抓帧；关闭（X）只隐藏，可从主窗按钮重开。
3. 点 `机身窗`（或 `--body-window`）：右侧开独立三面机身窗（约 658×312）；`主题：dark/studio` 切机身主题；背屏/EVF 与顶面肩屏跟主窗同步；点 `back.menu`/`back.af`/`front.release` 映射到整窗按键条（`front.release` 带快门联动）；点其它部位只提示未映射。
4. 主窗移动/改尺寸时已开面板自动重排（留 gap；不盖主窗；屏幕不足时左侧/下方/兜底）。面板全部是独立 Tk Toplevel，不阻塞主窗。

## 2. 测试/证据摘要（至 v24.0 首段）

- 新增 `tests/test_ui_window_layout.py`（9）+ `tests/test_ui_panels.py`（9）；collect **572**（源 def 558）；focused 82 passed；无字体子集 36 passed。
- 隐藏 Tk smoke：`v24_float_smoke.py`、`v24_body_smoke.py`（辅助 `.invoke()` 真实按钮回调；body 49 图元、镜像、肩屏、点击映射/主题/重开）。
- 三窗 CUA 截图（03:02–03:03，真实 Tk 窗口）：`docs/images/k3ii-v24-main-with-float.png`（918×1199，sha `DEB26832…`）、`k3ii-v24-float-monitor.png`（515×440，`EEB5C780…`）、`k3ii-v24-body-window.png`（658×312，`7954613A…`）；CUA `getWindows` 实测主窗外框 right 977、float x995/y83、body x995/y543（无重叠）。
- 全量 gate（572）：**572 passed, 0 skipped, 1 warning in 386.54 s**（pytest 387.2 / verify_all 21.8 / verify_lv 11.6 / consistency 0.7）；四项 **421.3 s**；**AV 148**；exit 0（`_analysis/m84_gate_full_572.txt`）；doc audit 162/162/0；verify_evening/selfcheck/demo/clean-clone 见 [收口 v24.0](PENTAX-K3II-收口-v24.0-2026-12-19.md)。

## 3. 文档地图

- v24.0：本入口、[计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)、[记录 v24.0](PENTAX-K3II-自主推进-v24.0-2026-12-19.md)、`_analysis/m84_m86_window_display.md`；截图 `docs/images/k3ii-v24-*.png`。
- v23.0：[收口 v23.0](PENTAX-K3II-收口-v23.0-2026-12-19.md)、[入口 v23.0](PENTAX-K3II-当前入口-v23.0-2026-12-19.md)、[记录 v23.0](PENTAX-K3II-自主推进-v23.0-2026-12-19.md)。
