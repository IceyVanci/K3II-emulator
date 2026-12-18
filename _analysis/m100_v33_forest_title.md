# m100 · v33.0：第 5 套宿主 UI 配色 forest + 机身窗标题随面 + reviewer-v30 addendum 修复

> 日期：2026-12-19 清晨场（05:49–05:5x，Asia/Shanghai）；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`；基线 v32.0 `3c80a3d`/`30c0b2e`（619 tests）；test 619→**620**。
> 内容：① 第 5 套宿主 UI 配色 **forest（森绿暗色）**；② 机身窗标题随显示面（三面/正面/背面/顶面；all==v24 原文）；③ reviewer-v30 对 v32 的 addendum 2 Minor 修复（无 prefs 时『记住窗口位置』状态文案；记住时 merge 保留不可见旧位置）+ 补 Float/Body auto 门控单测。

## 1. forest 第 5 套宿主 UI 主题

- `ui_theme.py`：新 `PALETTES["forest"]` 23 token（bg #0e1712 / canvas_deep #050b08 / accent #7ad39a / warn #ff8b82 …；全部 23 色唯一、hex 合法）；`UI_THEMES=(origin, daylight, nordic, midnight, forest)`；`UI_THEME_LABELS['forest']='forest 森绿暗色'`；docstring 5 套。
- `run_ui.py`：`--ui-theme` choices 增 `forest`；help/docstring 5 套；F9 循环顺序 origin→daylight→nordic→midnight→forest→origin（`next_ui_theme` 自动）。`app.cycle_ui_theme` docstring 同步。
- 只换宿主 Tk 窗口配色；PIL 示意屏/镜像像素、固件、镜像、检查点不变（逃生默认 origin 不变）。
- 测试：`test_ui_ui_theme.py` 目录 5 + forest label + 循环（midnight→forest、forest→origin；origin,-1→forest；nordic+6→midnight；nordic+5 不变；nordic+2→forest）；`test_ui_ui_theme_app.py` 5 步循环（daylight→nordic→midnight→forest→origin；forest bg #0e1712；step 5 不变；+4→forest→+1→origin）；`test_ui_ui_prefs.py` set(UI_THEMES) 5；`test_ui_panels` choices 含 forest。

## 2. 机身窗标题随显示面

- `body_view.py`：`BODY_FACE_TITLES`（all=`PENTAX K-3 II · 机身窗（宿主示意 · 三面）`；front/back/top 分别 `… · 正面/背面/顶面）`）；`body_window_title(face)` normalize 后返回（非法 ValueError）。
- `panels.py`：import `body_window_title`；BodyPanel `_build` `top.title(body_window_title(self.face))`（all 时 == 旧 `self.TITLE`）；`set_face` 开头更新 `top.title(...)`（F11/面按钮/隐藏面板同步都走）；Float 标题不动。
- 测试 `test_ui_body_view.py`：all==BodyPanel.TITLE、单面标题含对应面、互不同且≠all；非法 face ValueError。
- 隐藏 smoke `v33_theme_title_smoke.py` 实际 Tk：标题 all→`三面`，face_btn→`正面`，F11→`背面`→`顶面`→`三面`。

## 3. reviewer-v30 addendum 修复（`_analysis/m99_review_v32_addendum.md`）

| 项 | 修复 | 测试 |
|---|---|---|
| **Minor A** 无 `--prefs-file`（或写失败）时『记住窗口位置』仍称写入偏好/重启恢复 | `remember_window_positions` 接收 `_save_ui_prefs()` 的 bool：成功→原『写入偏好 positions；自动整理关时重启/重开恢复』；失败/未配置→『已记住窗口位置：N 个面板（仅本次会话；未配置 --prefs-file 或写入失败，重启不恢复）』 | `test_remember_window_positions_reads_rootxy_and_saves`：无 path app→`仅本次会话`/`未配置 --prefs-file`/`重启不恢复`，不含『写入偏好』 |
| **Minor B** 记住时整表替换 `_window_positions` 会丢当前不可见面板旧位置 | 改为 merge：`cur = dict(old); cur.update(out); self._window_positions = cur`；返回仍只含当前可见 out；无可见返回 {} 不改旧值 | 同测试：预置 body [600,300]（隐藏），记住 float/controls → `_window_positions` 与 prefs 均含三键（旧 body 保留） |
| **Nit** `_on_scale`/`set_face` 门控无专门单测 | 新 `test_float_scale_and_body_set_face_arrange_are_gated_by_auto_arrange`：Float `_on_scale` auto false 无 arrange / true 有一个；Body `set_face` auto false 无、auto true+visible 一个、auto true+hidden 无 | `test_ui_window_actions.py` +1 |

## 4. 证据

- 隐藏 smoke `_analysis/refs/v33_theme_title_smoke.py`：themes 5；`cycle_ui_theme(1)`×4 → forest，`bg #0e1712`、`accent #7ad39a`、状态『宿主 UI 配色：forest 森绿暗色…』；+1 → origin；标题 all/front/back/top/all 序列正确。
- 真实 CUA：`run_ui.py --realscreen --ui-theme forest --body-window --body-face back` → windows：main(33,26,1036,1240)、body(1083,57,526,312)；body 标题 `PENTAX K-3 II · 机身窗（宿主示意 · 背面）`；forest 主题 chrome 绿色可见。截图：`docs/images/k3ii-v33-forest-main.png`（1036×1240；sha256 `7A78D38ED83F28C3D9DC934C5CC824888312946DDBA88ED8BE220178CFBAC1B8`）、`docs/images/k3ii-v33-forest-body-back-title.png`（526×312；`1CF33AD5D28C95D4474E30714DF76F996B98ADAC40E0FF5AB589DDC0725B04AF`）。

## 5. 测试计数

- collect **620**（619 +1 gating test）；源 def **606**；focused **130 passed**；无字体 **125 passed, 5 skipped**。
- 既有默认 origin 像素/主题锚点未变（`test_ui_ui_theme` 默认 origin=恒等 + 既有 UI tests 过）。
## 8. 全量验证（提交前）

- **620 passed, 0 skipped, 1 warning in 345.68 s**（pytest 346.3 / verify_all 19.2 / verify_lv 10.5 / consistency 0.7）；四项 **376.7 s**；AV 148；wrapper **exit 0**（05:52:20–05:58:37）→ `_analysis/m100_gate_full_620.txt`。
- collect 620 / 源 def 606；focused **130 passed**；无字体 **125 passed, 5 skipped**；doc audit 162/162/0；consistency 一致。
- verify_evening/selfcheck/demo/clean-clone 见 `PENTAX-K3II-收口-v33.0-2026-12-19.md` 与推进记录。

## 6. 诚实边界

- forest 只是第 5 套宿主 Tk 窗口配色；不改 PIL 示意屏/镜像像素/固件；没有图像后处理；默认 origin 外观不变。
- 标题随面是宿主 Tk Toplevel 标题文字（all 保持旧原文；单面显示对应面），v29–v32 截图里单面窗标题仍是旧『三面』文字（历史截图）；v33 起已更新；窗口尺寸/内容不变（CUA body 526×312 是 only-body + back 单面 caption 自然宽；不是 v29 536 因主题/pixel 差异，属 caption 宽正常浮动）。
- addendum 2 Minor 已在 v33 修（v32 已过 gate 的字段行为除文案/merge 外不变；merge 更保守）；v32 addendum 的剩余 Nit（CLI argparse 级测试）仍仅有隐藏 Tk 优先级复验与 run_ui 文本断言。
- 无固件/镜像/检查点/引擎改动；未跑 soak；多屏/DPI 未穷举。

## 7. 文件

- 代码：`k3ii/ui/ui_theme.py`、`k3ii/ui/body_view.py`、`k3ii/ui/panels.py`、`k3ii/ui/app.py`、`run_ui.py`；测试：`test_ui_ui_theme.py`、`test_ui_ui_theme_app.py`、`test_ui_ui_prefs.py`、`test_ui_panels.py`、`test_ui_body_view.py`、`test_ui_ui_prefs_app.py`、`test_ui_window_actions.py`。
- 截图 2 张 `docs/images/k3ii-v33-forest-*.png`；报告 `m100_v33_forest_title.md`；addendum `m99_review_v32_addendum.md`。
