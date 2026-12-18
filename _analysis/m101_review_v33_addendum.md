# m101 · v33.0 最终复核 addendum（reviewer-v30，只读）

> 复核时间：2026-12-19 06:04–06:12（Asia/Shanghai）。对象：**HEAD `d1807f1`（v33 clean 报告）**，v33 代码/测试/文档/截图 `8820985`；与 v32 `3c80a3d` 对比（`git diff 8820985~1 8820985`）。
> 只读；唯一写入本文件。未跑全量 gate；跑了 v33 相关 7 个测试文件 **37 passed**（`-p no:cacheprovider`）、`--collect-only` **620**（71 文件合计）、纯逻辑核对 forest 23 token 唯一；看截图 2 张并核 sha/dims。

## 0. 结论

- **最终复核通过：无 Blocker、无 Major、无 Minor。** addendum 的 2 Minor + gating 单测确认已修；v33 新代码（forest 第 5 套、机身窗标题随面）与文档/截图一致；未发现把宿主窗口/配色/标题说成固件或真机。
- 仅 2 个 **Nit**（不影响功能/门禁，见 §3）：`keybindings.py:22` 的 F9 `desc` 仍写 4 套循环（无 UI 消费）；v33 收口第 35 行 `文档门禁` 仍是 `__DOCGATE__` 占位（m100 报告称 doc audit 162/162/0 通过）。

## 1. addendum 两项 Minor + gating 单测（确认已修）

- **Minor A（无 prefs 文案）已修**：`app.py:1020-1024` 取 `saved = bool(self._save_ui_prefs())`；成功→原『写入偏好 positions…』；失败/无 path→『已记住窗口位置：N 个面板（仅本次会话；未配置 --prefs-file 或写入失败，重启不恢复）』。测试 `test_remember_window_positions_reads_rootxy_and_saves` 新增无 path app 断言（含 `仅本次会话`/`未配置 --prefs-file`/`重启不恢复`，且不含 `写入偏好`）；已过。
- **Minor B（merge 保留隐藏旧位置）已修**：`app.py:1017-1019` `cur = dict(old or {}); cur.update(out); self._window_positions = cur`；`out` 仍只含本次可见项、返回值不变；无可见返回 {} 不改旧值。测试预置隐藏 body [600,300] → 记住 float/controls 后 `_window_positions` 与 prefs `positions` 三键均在；已过。
- **gating 单测已补**：`tests/test_ui_window_actions.py:180` `test_float_scale_and_body_set_face_arrange_are_gated_by_auto_arrange`（Float `_on_scale`: auto False 不排/True 排一次；Body `set_face`: False 不排、True+visible 排、True+hidden 不排）；我定向跑过（37 passed 含此文件）。

## 2. v33 新代码审查（forest + 标题随面）

- **forest 第 5 套（通过）**：`ui_theme.py:47-56` forest palette；`UI_THEMES` 5（:57）；`UI_THEME_LABELS['forest']='forest 森绿暗色'`（:63）；`run_ui.py:128` choices 增 forest、help/docstring 5 套；`app.cycle_ui_theme` 用 `next_ui_theme`（`UI_THEMES` 驱动）→ 循环 origin→daylight→nordic→midnight→forest→origin。我用纯逻辑核对：5 套 palette 均 **23 token 且 23 个 hex 互异**、键集合与 ORIGIN_TOKENS 相同；`theme_color_map('origin','forest')`/('forest','origin') 的 bg 互换正确（`#141414`↔`#0e1712`）；ORIGIN_TOKENS 未改（diff 只加 docstring 行 + forest 块），默认 origin 不变。既有主题/循环/重着色测试已按 5 步更新并全过。
- **机身窗标题随面（通过）**：`body_view.py:12-16` `BODY_FACE_TITLES`（all 与 BodyPanel.TITLE 全等，4 个标题互异、单面标题均含『宿主示意』）；`:32-34` `body_window_title` normalize 后取表（非法 ValueError）；`panels.py:344` `_build` 用 `top.title(body_window_title(self.face))`；`:589` `set_face` 开头更新 title（面按钮/F11/隐藏同步/恢复均覆盖）；`BodyPanel.TITLE` 保留三面原文。我看了 `docs/images/k3ii-v33-forest-body-back-title.png`：标题栏确为『PENTAX K-3 II · 机身窗（宿主示意 · 背面）』、526×312，forest 深绿显示正常；两张截图尺寸/sha 与 m100 一致（main 1036×1240 `7A78D38E…`；body 526×312 `1CF33AD5…`）。其它文件 `top.title(self.TITLE)`（Float/Controls）未受影响，标题不改窗口尺寸/内容。
- **回归面**：v33 diff 只动 `app.py/body_view.py/panels.py/ui_theme.py/run_ui.py` + tests/docs/images（无固件/镜像/检查点/引擎）；原 v32 positions/门控/F11/回滚逻辑在 diff 中仅 remember 两处改动。我跑 `test_ui_ui_theme{,_app}/body_view/panels/ui_prefs{,_app}/window_actions` 共 **37 passed**；`--collect-only` **620**；`_analysis/m100_gate_full_620.txt` 读得 620 passed / 345.68 s / 四项 376.7 s / exit 0（未重跑）。

## 3. 文档 / 诚实边界 / Nit

- README 顶部、入口 v33、收口 v33、m100 叙述一致：forest 明说**仅宿主 Tk 配色**、不改 PIL 示意屏/镜像/固件/检查点/引擎；标题只是 Toplevel 标题文本（且注明 v29–v32 历史截图单面标题还是旧『三面』原文）；未把隐藏 `.invoke()`/CUA 只读截图说成真实鼠标输入；addendum 的 2 Minor 修复与测试名对得上。v26 时代『4 套』字样是历史文档，不是当前不一致。
- **Nit 1**：`k3ii/ui/keybindings.py:22` 的 F9 `desc` 仍是『切换宿主界面配色主题（origin→daylight→nordic→midnight）』，未加 forest。该 `desc` 未见 UI/提示消费（`shortcut_hint` 用 display/label，`compact_hint` 静态），仅 `.rows()` 元数据，故不影响功能；建议下次顺手补 forest。
- **Nit 2**：`docs/PENTAX-K3II-收口-v33.0-2026-12-19.md:35` `| 文档门禁 | __DOCGATE__ | 收口后复跑 |` 在 HEAD `d1807f1` 仍是占位（m100 报告写 doc audit 162/162/0；其余 verify/selfcheck/demo/clean-clone 行均已填数）。建议补填后删占位（v30 当时也留过同类占位）。
- 未独立复核：v33 真实 CUA 的窗口 bounds 仅文档叙述（截图/标题我看过；未操作桌面、未发系统输入）；多屏/DPI 未穷举；未跑 v33 全量 gate/verify/clean-clone（读日志确认）。工作树仅有 untracked `debug.log`（未纳入 v33 commit，非本次复核对象）。

（addendum 完）
