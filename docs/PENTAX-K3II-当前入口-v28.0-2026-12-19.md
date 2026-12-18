# PENTAX K-3 II 固件模拟器 · 当前入口 v28.0（2026-12-19 凌晨场 · GFX 对标窗口显示：宿主窗口偏好/持久化恢复）

> **最新入口**（优先于 [v27.0 入口](PENTAX-K3II-当前入口-v27.0-2026-12-19.md)、[v26.0](PENTAX-K3II-当前入口-v26.0-2026-12-19.md)、[v25.0](PENTAX-K3II-当前入口-v25.0-2026-12-19.md)、[v24.0](PENTAX-K3II-当前入口-v24.0-2026-12-19.md) 及更早）。
> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；取本机时间、11:30 前持续推进不早停）。计划 [自主长程计划 v24.0（02:25→11:30）](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)。
> 上一段：[收口 v27.0](PENTAX-K3II-收口-v27.0-2026-12-19.md)（Control Panel 宿主联动；`5d9cbcc`；596 tests）；本轮 **603 tests**；报告 `_analysis/m94_m95_v28_ui_prefs.md`。

## 0. 现在是什么

- 可选 **`--prefs-file PATH`**（`run_ui.py`）：提供时启动读取 / 变化时原子保存**宿主窗口偏好 JSON**；不提供则完全不读写（v27 行为不变）。
- 保存内容仅宿主 UI 状态：`ui_theme`（origin/daylight/nordic/midnight）、`body_theme`（dark/studio）、三面板 open、float **Pin** 与 **1×/2×**；**不保存**固件/镜像/检查点/宿主参数/屏幕页面/手动窗口坐标。
- 恢复：`--prefs-file` 启动自动打开保存时开着的面板（按保存的 Pin/缩放/body 主题/UI 配色），right-column 跟随重排；真窗实测只给 `--prefs-file _analysis/refs/v28_prefs_demo.json`（daylight + studio + 三面板）即恢复四窗：main 1036×1240、float/body/controls @x1265 y10/458/778，无叠、bottom1436。
- 保存触发：开/关面板、`cycle_ui_theme`（F9/控制窗按钮）、float `Pin`/`缩放` 按钮、机身窗 `主题` 按钮、主窗 `close()`；隐藏 smoke：操作后 JSON 更新，重启第二个 TkApp 恢复 daylight+studio+三面板+Pin+2×、颜色/按钮/topmost/canvas 960×640/body studio 画布；坏 JSON → 默认+warning+状态栏提示不崩溃。
- `ui_prefs.py` 纯逻辑：`PREFS_VERSION=1`；`default_prefs/sanitize_prefs/prefs_to_layout_kwargs/load_prefs/save_prefs`；严格 bool/int/白名单校验；坏文件缺失不抛；读失败→默认+警告；写 `<name>.tmp`+`os.replace` 原子替换、失败清 tmp 不抛；未知键忽略；warnings 记录状态栏。
- 优先级：偏好文件存在时其 `ui_theme`/`body_theme` **覆盖** CLI `--ui-theme`/`--theme`（help 已说明）。无 `--prefs-file` 不落盘、不自动创建默认文件。
- **诚实边界**：只持久化宿主窗口 UI 状态；不是相机设置/固件/镜像/检查点；宿主参数/屏幕内容不保存；无图像后处理/光学/音频/六面；写失败/多实例/强杀边界见报告。
- 测试 **603**（596 + 7：`test_ui_ui_prefs.py` 4 + `test_ui_ui_prefs_app.py` 3）；focused **113 passed**；无字体 **108 passed, 5 skipped**；3 张恢复截图 `docs/images/k3ii-v28-prefs-restored-*.png`。

## 1. 怎么用

1. 首次：`python run_ui.py --realscreen --prefs-file F:\path\ui_prefs.json`；可继续加 `--controls-window` / `--ui-theme` 等。操作面板/主题/Pin/缩放后自动写入该 JSON（也可只放一份预置 JSON 后只传 `--prefs-file` 启动恢复）。
2. 重启同一命令：自动恢复上次保存的宿主 UI 配色、body 主题、三面板开关、float Pin 与缩放；未知/损坏字段回退默认并状态栏警告。
3. 不传 `--prefs-file`：和 v27 完全一样，不读不写任何偏好文件（默认 origin/dark/面板全关或按 CLI flags）。
4. 预置示例（`_analysis/refs/v28_prefs_demo.json`，ignored）：`{"version":1,"ui_theme":"daylight","body_theme":"studio","panels":{"float":{"open":true,"pinned":false,"scale":1},"body":{"open":true},"controls":{"open":true}}}`。

## 2. 验证摘要（v28.0 收口前）

- 新测试：`test_ui_ui_prefs.py` 4（默认/catalog、sanitize 全分支、prefs_to_layout_kwargs+WindowLayout、save/load/原子/错误）；`test_ui_ui_prefs_app.py` 3（snapshot、_save_ui_prefs 各路径、run_ui 静态文案/透传/优先级 help）。
- collect **603** / 源 def **589**；focused **113 passed**；无字体 **108 passed, 5 skipped**。
- 隐藏 Tk smoke `_analysis/refs/v28_prefs_smoke.py` 通过（保存/恢复/坏文件三路径，输出见报告 §2.1）。
- 真实 CUA（只传 `--prefs-file`）：四窗恢复 daylight+studio；bounds main(215,193,1036,1240)、float(1265,10,515,440)、body(1265,458,662,312)、controls(1265,778,450,658)；截图 3 张（`k3ii-v28-prefs-restored-main-daylight.png` `BD2FF4E2…4027`、`...-body-studio.png` 662×312 `1C461C82…8BB52`、`...-controls.png` 450×658 `B3359FFF…29677`）。
- 全量 gate（603）/verify/selfcheck/demo/clean-clone/文档门禁：见 [收口 v28.0](PENTAX-K3II-收口-v28.0-2026-12-19.md) / 推进记录。

## 3. 文档地图

- v28.0：本入口、[收口 v28.0](PENTAX-K3II-收口-v28.0-2026-12-19.md)、报告 `_analysis/m94_m95_v28_ui_prefs.md`、截图 `docs/images/k3ii-v28-*.png`。
- v27.0：[收口 v27.0](PENTAX-K3II-收口-v27.0-2026-12-19.md)（`5d9cbcc`；Control Panel 联动；596 tests）。
- v26.0：[收口 v26.0](PENTAX-K3II-收口-v26.0-2026-12-19.md)（`1cff3b7`；UI 主题/整理窗口；593 tests）；v25：[收口 v25.0](PENTAX-K3II-收口-v25.0-2026-12-19.md)；v24：[收口 v24.0](PENTAX-K3II-收口-v24.0-2026-12-19.md)。
