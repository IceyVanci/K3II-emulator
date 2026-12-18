# PENTAX K-3 II 固件模拟器 · 收口 v33.0（2026-12-19 清晨场 · GFX 对标窗口显示：forest 第 5 套配色 + 机身窗标题随面 + 复核细节）

> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；持续到 11:30、不早停）。goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`（rev3）。
> 计划 [自主长程计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)；记录 [自主推进 v24.0](PENTAX-K3II-自主推进-v24.0-2026-12-19.md)；入口 [v33.0](PENTAX-K3II-当前入口-v33.0-2026-12-19.md)；报告 `_analysis/m100_v33_forest_title.md`；上一段 [收口 v32.0](PENTAX-K3II-收口-v32.0-2026-12-19.md)（`3c80a3d`；619 tests）；复核 `_analysis/m99_review_v32_addendum.md`。

## 0. 一句话

v33.0：新增第 5 套宿主 UI 配色 **forest（森绿暗色）**（`--ui-theme forest`；F9 循环 origin→daylight→nordic→midnight→forest→origin；23 新 token、仅宿主 Tk）；**机身窗标题随显示面**（`body_window_title`；三面/正面/背面/顶面，all 保持 v24 原文）；修复 reviewer-v30 addendum 2 Minor（无 prefs 时『记住窗口位置』用『仅本次会话…不落盘』文案；记住时 merge 保留不可见旧位置）+ 补 Float/Body auto 门控单测。测试 619→**620**；隐藏 smoke + 真实 CUA `--ui-theme forest --body-face back` 截图。

## 1. 交付

- `ui_theme.py`：forest palette 23 token；UI_THEMES 5；label；docstring。`run_ui.py`：`--ui-theme` choices 增 forest，help/docstring；`app.cycle_ui_theme` docstring。
- `body_view.py`：BODY_FACE_TITLES + body_window_title；`panels.py`：`_build`/`set_face` 更新 `top.title(body_window_title(self.face))`。
- `app.py`：remember 成功/失败文案分支；`_window_positions` merge；`remember` docstring。
- 测试：ui_theme/ui_theme_app/prefs 5 主题断言与循环；body_view 标题；panels choices；prefs_app remember merge+无 path；window_actions +1 gating test。

## 2. 证据

- 隐藏 smoke `_analysis/refs/v33_theme_title_smoke.py`：after +4 forest bg #0e1712 accent #7ad39a 状态『forest 森绿暗色』；+1 origin；标题 三面→正面→背面→顶面→三面。
- 真窗 CUA：main(33,26,1036,1240)、body(1083,57,526,312)、body title `…· 背面）`；`docs/images/k3ii-v33-forest-main.png`（`7A78D38E…B1B8`）、`docs/images/k3ii-v33-forest-body-back-title.png`（`1CF33AD5…4AF`）。

## 3. 验证

| 项 | 结果 | 证据 |
|---|---|---|
| collect / 源 def | **620** / **606**（v32 619/605 +1） | 本轮实测 |
| focused | **130 passed** | 本轮实测 |
| 无字体 focused | **125 passed, 5 skipped** | 本轮实测 |
| 新增测试 | `test_ui_window_actions.py` +1（Float/Body auto 门控）；ui_theme/ui_theme_app/prefs/body_view/panels 更新 forest+标题；prefs_app remember 断言扩展 | 报告 §3/§5 |
| 隐藏 Tk smoke | `v33_theme_title_smoke.py` 通过 | `_analysis/refs/` |
| 真窗 CUA | forest main/body 截图 2 张；body 标题含背面 | CUA |
| 全量 gate（620） | **620 passed, 0 skipped, 1 warning in 345.68 s**（pytest 346.3 / verify_all 19.2 / verify_lv 10.5 / consistency 0.7）；四项 **376.7 s**；**AV 148**；wrapper **exit 0**（05:52:20–05:58:37 本机） | `_analysis/m100_gate_full_620.txt` |
| verify_evening | **exit 0 / 全部通过**（9 段 16 项 OK；最终 06:01:04 本机） | `_analysis/m100_verify_evening.txt` |
| selfcheck / demo | `--selfcheck` **exit 0、自检结果全部通过**（4 源 OK）；`run_demo.py --fast` **exit 0** | `_analysis/m100_selfcheck.txt`、`m100_demo_fast.txt` |
| 文档门禁 | doc audit 162/162/0；consistency 全部一致（最终复跑 06:1x） | 本轮实测 |
| clean-clone | HEAD `8820985`：**zip 8,984,226 B；初始 4002 = tracked 4000 + 2**；collect **620**（1.45 s）；selfcheck 全部通过（exit 0，3.0 s）；focused **130 passed**（exit 0，5.7 s）；`--fast` **30.2 s** 四项 OK（pytest SKIP，30.1 s）；demo `--fast` exit 0；副本 `F:\gfx100s-emulator\_audit_cleanclone_v33_final` | `_analysis/m100_clean_clone_v33_final.md` |

## 4. 诚实边界 / 未做

1. forest 仅第 5 套宿主 Tk 配色；不改 PIL 示意屏/镜像像素/固件/检查点/引擎；默认 origin 不变；无图像后处理。
2. 标题随面只是宿主 Toplevel 标题文字（all 保持 v24 原文）；v29–v32 历史截图的单面标题仍是旧『三面』文字；不改窗口尺寸/内容。
3. addendum 2 Minor 在 v33 修（无 prefs 时『仅本次会话…未配置 --prefs-file 或写入失败，重启不恢复』；merge 保留不可见旧位置）；v32 行为除文案/merge 更保守外不变；CLI argparse 级测试仍只有隐藏 Tk 优先级复验 + run_ui 文本断言。
4. v32 其它边界照旧（positions 仅 auto 关生效、需点记住、不自动跟踪拖动；不穷举多屏/DPI）。
5. 未改固件/镜像/检查点；未跑 soak。

## 5. 文件

- 代码：`k3ii/ui/ui_theme.py`、`k3ii/ui/body_view.py`、`k3ii/ui/panels.py`、`k3ii/ui/app.py`、`run_ui.py`；测试：`tests/test_ui_ui_theme.py`、`test_ui_ui_theme_app.py`、`test_ui_ui_prefs.py`、`test_ui_panels.py`、`test_ui_body_view.py`、`test_ui_ui_prefs_app.py`、`test_ui_window_actions.py`。
- 报告 `m100_v33_forest_title.md`；截图 `docs/images/k3ii-v33-forest-*.png`（2 张）；日志 `m100_*`。
- 文档：本文件、`docs/PENTAX-K3II-当前入口-v33.0-2026-12-19.md`、推进记录/计划 §9、README/审计。
