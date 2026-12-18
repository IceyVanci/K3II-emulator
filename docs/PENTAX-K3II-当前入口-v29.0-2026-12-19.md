# PENTAX K-3 II 固件模拟器 · 当前入口 v29.0（2026-12-19 凌晨场 · GFX 对标窗口显示：机身窗单面视图）

> **最新入口**（优先于 [v28.0 入口](PENTAX-K3II-当前入口-v28.0-2026-12-19.md)、[v27.0](PENTAX-K3II-当前入口-v27.0-2026-12-19.md)、[v26.0](PENTAX-K3II-当前入口-v26.0-2026-12-19.md)、[v25.0](PENTAX-K3II-当前入口-v25.0-2026-12-19.md)、[v24.0](PENTAX-K3II-当前入口-v24.0-2026-12-19.md)）。
> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；取本机时间、11:30 前持续推进不早停）。计划 [自主长程计划 v24.0（02:25→11:30）](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)。
> 上一段：[收口 v28.0](PENTAX-K3II-收口-v28.0-2026-12-19.md)（宿主窗口偏好；`edc6b50`；603 tests）；本轮 **607 tests**；报告 `_analysis/m96_v29_body_faces.md`。

## 0. 现在是什么

- **机身窗面视图**：`全部（正/背/顶）`→`正面`→`背面`→`顶面`→循环；机身窗工具条 `面：…（点此切换）` 或 **F11**；CLI `--body-face {all,front,back,top}`；偏好 JSON `body_face`（`--prefs-file` 优先于 CLI；缺省 all）。
- 单面只画该面 `body_parts` 并 `scale_parts` 等比居中（6px padding；正/背 360×210、顶 420×210，**同高 210**；全部仍 640×210）。部件数 all 49 / front 14 / back 17 / top 18；背屏/EVF 镜像仅背面或全部（back.lcd/eyecup），肩屏仅顶面或全部（top.lcd），正面无镜像。
- 单面时隐藏工具条映射提示（避免撑宽），caption 换单面说明（例：`单面机身（背面）· 主题 studio · 宿主矢量示意（非贴图/非固件）；背屏/EVF 为主窗镜像（非固件像素）`）；窗口高仍 312，宽由 caption 自然宽 499–536；all 四窗宽 body 799（面按钮+提示）。
- F11：`BodyPanel.cycle_face`（重画/重排/存偏好）或未开机身窗时 `app.body_face` 存储 + 状态栏『机身窗未开：显示面 → …（F7 开机身窗后生效）』；`--prefs-file` 的 `body_face` 可恢复单面（隐藏 smoke：back 重启后面板 back、360×210、背屏/EVF 镜像在）。
- **诚实边界**：单面是已有三面矢量（正/背/顶）的隔离查看——**不是 GFX 六面、不是独立每面窗口、不是贴图、不放大不加细节**；背/顶/正已有屏/肩屏关系；不碰固件/镜像/检查点/引擎；无图像后处理。
- 测试 **607**（603 + 4：`test_ui_body_view.py` 3 + prefs_app `_cycle_body_face` 1）；focused **117 passed**；无字体 **112 passed, 5 skipped**；4 张单面/all 截图 `docs/images/k3ii-v29-body-*.png`。

## 1. 怎么用

1. 开机身窗（`F7` 或工具栏 `机身窗`），点 `面：…` 或按 **F11** 循环 全部→正面→背面→顶面；或启动 `--realscreen --body-face back` / `--prefs-file …`（JSON 里 `"body_face":"back"`）。
2. 单面窗口里仍可点该面可映射部件（正 `front.release`→S1；背 `back.menu`→MENU、`back.af`→AF 等）；背面/顶面镜像随主窗抓帧自动更新。
3. 想恢复三面：再循环到全部（或 `--body-face all`/把 JSON `body_face` 改 all）；prefs 会把面状态保存。
4. 其它 v24–v28 功能照旧（float/controls/主题/整理窗口/偏好/面板联动）。

## 2. 验证摘要（v29.0 收口前）

- 新/改测试：`test_ui_body_view.py` 3（目录/循环/非法；caption all==v24 且单面文案互异；同高变窄 sanity）；`test_ui_ui_prefs.py` 4（默认/自定义含 body_face；四合法值/非法回退）；`test_ui_ui_prefs_app.py` 4（+ `_cycle_body_face` 无面板/有面板/兜底）；`test_ui_keybindings.py` 5（12 行/F11/hint/dispatch）；其余既有通过。
- collect **607** / 源 def **593**；focused **117 passed**；无字体 **112 passed, 5 skipped**。
- 隐藏 Tk smoke `_analysis/refs/v29_face_smoke.py` 通过（canvas/parts/faces/lcd/evf/shoulder 按面、front.release 点击、F11、无面板 F11、prefs body_face back 重启恢复；输出见报告 §2.1）。
- 真实 CUA：all 四窗（v28 prefs 无 body_face→all；daylight+studio）：main 1036×1240 @(241,193)、float @(1291,10,515,440)、body @(1291,458,799,312)、controls @(1291,778,452,658) 无叠；单面：front 515×312 @(1213,187)（origin dark）、back 536×312 @(1395,224)（daylight studio）、top 499×312 @(1369,224)（midnight dark）；4 张截图。
- 全量 gate（607）/verify/clean-clone/文档门禁：见 [收口 v29.0](PENTAX-K3II-收口-v29.0-2026-12-19.md) / 推进记录。

## 3. 文档地图

- v29.0：本入口、[收口 v29.0](PENTAX-K3II-收口-v29.0-2026-12-19.md)、报告 `_analysis/m96_v29_body_faces.md`、截图 `docs/images/k3ii-v29-body-*.png`。
- v28.0：[收口 v28.0](PENTAX-K3II-收口-v28.0-2026-12-19.md)（`edc6b50`；宿主偏好；603 tests）；v27.0：[收口 v27.0](PENTAX-K3II-收口-v27.0-2026-12-19.md)（`5d9cbcc`；Control Panel 联动；596）。
