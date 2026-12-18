# PENTAX K-3 II 固件模拟器 · 当前入口 v32.0（2026-12-19 清晨场 · GFX 对标窗口显示：记住窗口位置 + reviewer-v30 复核修复）

> **最新入口**（优先于 [v31.0 入口](PENTAX-K3II-当前入口-v31.0-2026-12-19.md)、[v30.0](PENTAX-K3II-当前入口-v30.0-2026-12-19.md)、[v29.0](PENTAX-K3II-当前入口-v29.0-2026-12-19.md)、[v28.0](PENTAX-K3II-当前入口-v28.0-2026-12-19.md) 及更早）。
> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；取本机时间、11:30 前持续推进不早停）。计划 [自主长程计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)。
> 上一段：[收口 v31.0](PENTAX-K3II-收口-v31.0-2026-12-19.md)（Control Panel #20 JPEG；`88d117b`；613 tests）；本轮 **619 tests**；报告 `_analysis/m99_v32_positions_reviewfix.md`；复核 `_analysis/m97_review_v30.md`。

## 0. 现在是什么

- **记住窗口位置**：控制窗新按钮 `记住窗口位置` → `app.remember_window_positions()` 读取可见已开面板的 geometry 坐标→ `app._window_positions` / prefs `positions`（{float:[x,y],body:[x,y],controls:[x,y]}）；自动整理**关**时，重启/重开面板 `open_panel` 会 `panel.move(x,y)` 恢复记住的位置（init 不再在 350ms 后自动排）；自动整理开仍自动排（positions 保留不生效）。控制窗 587×658；位置演示 CUA 见报告。
- **auto_arrange 门控修复（reviewer-v30 Major）**：prefs 恢复+auto=false 时 init 不再 after350 自动排；`_debounced_arrange`/`_delayed_arrange` 执行时验 auto；Float `_on_scale`、Body `set_face`（且 visible）仅在 auto 开时 arrange。
- **`--no-auto-arrange` 优先级更正（v32）**：`TkApp(auto_arrange=None)`（None=用 prefs/默认 True）；`run_ui` 只有显式给 `--no-auto-arrange` 才传 False → **显式 CLI 优先于 prefs 的 auto_arrange**（与 v30 旧措辞不同；v30 文档已加注）。
- **机身窗关闭时 F11**：现在按 `window_layout.is_open('body')` 判定；关后 F11 存 `app.body_face`、同步隐藏 panel.face、状态『机身窗未开…F7…』（不再走隐藏 panel.cycle_face）；F7 重开直接新面。
- **open_panel show 失败**：回滚本次 wl.open、状态『窗口打开失败：…』、返回 False，不再让 open_all 留『layout 已开但窗口不在』脏状态。
- **诚实边界**：宿主窗口管理与宿主显示；无固件/镜像/检查点/引擎改动；无图像后处理；positions 仅 auto 关时生效、需点『记住窗口位置』才采样；几何坐标本机 x 有 ~7px 外框偏移（y 一致）；控制窗 498→587 宽；未穷举多屏/DPI。
- 测试 **619**（613 +6：window_actions 4 + prefs_app 1 + controls_panel 1；源 def 605）；focused **129 passed**；无字体 **124 passed, 5 skipped**；1 张 v32 控制窗截图。

## 1. 怎么用

1. 控制窗点 `自动整理：开` → 关（或 `--no-auto-arrange` / prefs `"auto_arrange": false`）。把浮屏/机身/控制窗拖到喜欢位置，点控制窗 `记住窗口位置` → 状态栏『已记住窗口位置：N 个面板…』并写 prefs `positions`。关闭主窗重开（或 `--prefs-file` 启动）：三面板回到记住的位置；`自动整理开` 时仍自动排（不用 positions）。
2. 想恢复自动排布再点 `自动整理：开`（或 F10 手动整理窗口）。全部开/关按钮同 v30。
3. v29 单面（F11/面按钮）、v28 prefs、v31 #20、v27 联动照旧；F11 在机身窗关闭时只存面并提示 F7；F7 重开取新面。

## 2. 验证摘要（v32 收口前）

- 新/改测试：window_actions +4（delayed/debounced 门控；show 失败回滚+open_all 计数；auto off 恢复位置/auto on 不应用；关闭 body 的 F11 存储）；prefs_app +1（remember geometry→保存→无可见提示）；controls_panel +1（记住位置按钮/无能力）；prefs positions 断言。collect **619** / def **605**；focused **129 passed**；无字体 **124 passed, 5 skipped**。
- 隐藏 smoke `_analysis/refs/v32_positions_smoke.py`：auto=false + positions 启动后 0.9s 无 arrange、位置保持；remember geometry 返回 saved 原值；body 关→F11→front/panel.face/status；重开 face front + pos (340,500)；显式 auto=True 覆盖 prefs=false，None 用 false。
- 真实 CUA：positions prefs（auto=false；float[1550,10]/body[1550,458]/controls[1550,778]）启动 8s 后 main(33,26,1036,1240)、float(1557,10,515,440)、body(1557,458,790,312)、controls(1557,778,587,658)；控制窗截图 `docs/images/k3ii-v32-controls-remember-positions.png`（587×658；`05A7C396…4DCB`）。
- reviewer-v30 报告 `_analysis/m97_review_v30.md`（无 Blocker/1 Major/4 Minor）逐项修复见报告 §2 与 `m99_v32_positions_reviewfix.md` §2。
- 全量 gate（619）/verify/clean-clone/文档门禁：见 [收口 v32.0](PENTAX-K3II-收口-v32.0-2026-12-19.md) / 推进记录。

## 3. 文档地图

- v32.0：本入口、[收口 v32.0](PENTAX-K3II-收口-v32.0-2026-12-19.md)、报告 `_analysis/m99_v32_positions_reviewfix.md`、review `_analysis/m97_review_v30.md`、截图 `docs/images/k3ii-v32-controls-remember-positions.png`。
- v31.0：[收口 v31.0](PENTAX-K3II-收口-v31.0-2026-12-19.md)；v30.0：[收口 v30.0](PENTAX-K3II-收口-v30.0-2026-12-19.md)；v29.0：[收口 v29.0](PENTAX-K3II-收口-v29.0-2026-12-19.md)。
