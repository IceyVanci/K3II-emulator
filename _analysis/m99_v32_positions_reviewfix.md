# m99 · v32.0 窗口位置记忆 + reviewer-v30 复核修复（auto_arrange 门控/F11/异常/优先级）

> 日期：2026-12-19 清晨场（05:34–05:4x，Asia/Shanghai）；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`；基线 v31.0 `88d117b`/`f07577f`（613 tests）；test 613→**619**。
> 内容：① v32 新功能「记住窗口位置」：控制窗按钮 `记住窗口位置` + prefs `positions`（Float/Body/Controls 屏幕坐标）；自动整理关时重启/重开按记下的位置还原；② reviewer-v30 独立复核（`_analysis/m97_review_v30.md`，无 Blocker / 1 Major / 4 Minor）逐项修复并加测试/隐藏 smoke 回归。

## 1. v32.0 记住窗口位置（positions）

- `ui_prefs.py`：`default_prefs` 增 `positions: {}`；`sanitize_prefs` 校验 `positions`（dict；仅 float/body/controls；值需 `[x,y]` 非 bool 整数 ±100000；逐项非法忽略+warning；非对象 warning）；docstring。`prefs_to_layout_kwargs` 不变。
- `TkApp._window_positions` 启动从 valid prefs 读入；`ui_prefs_snapshot` 写 `positions`；`remember_window_positions()`：遍历可见已开 panel，用 **`top.geometry()` 的 `+x+y`**（避开窗口边框偏移；无 geometry 的 fake 回退 `winfo_rootx/y`）→ `{key:[x,y]}`；写 `_window_positions` + `_save_ui_prefs()`；状态栏『已记住窗口位置：N 个面板（写入偏好 positions；自动整理关时重启/重开恢复）』；无可见面板不改旧值、提示；返回 dict。
- `open_panel`：**auto_arrange 关**时若有 `_window_positions[key]` → `panel.move(x, y)`（新开/重启/全部打开都会应用）；auto 开则仍自动排（不应用记忆位置）。
- `ControlsPanel`：qrow2 新按钮 `记住窗口位置`（`pos_btn`）→ `_act_remember_positions`；无能力 False+状态。控制窗宽 498→**587**×658（仍 < body 790；两行按钮全显示：qrow2 = 浮动屏幕窗 开/关 / 机身窗 开/关 / 界面配色 / 收起全部面板 / 记住窗口位置）。
- 语义：positions 是**记住的屏幕位置**，不是自动跟踪每个拖动；用户把窗口拖到想要位置后点按钮、或关主窗（关闭会写当前 positions 吗？——不会自动采样，需在关前点记住；v32 文档明说）。恢复仅 auto_arrange 关时；auto 开继续自动排。

## 2. reviewer-v30 复核修复（均已回归）

| 发现 | 修复 | 回归 |
|---|---|---|
| **Major**：prefs 恢复 + auto_arrange=false 时 init `after(350, arrange_panels)` 仍自动排一次 | init restore 的 after350 加 `if auto_arrange` 门控，并改调 `_delayed_arrange`（执行时再验 auto/closed）；`_debounced_arrange` 同加 auto 门控；新增 `_delayed_arrange` helper 用于 init/open 的 350ms 延迟 | 隐藏 smoke：auto=false + 三面板 positions 恢复，0.9s 内 `arrange_calls==0`、三 panel `_pos` 保持 (300,120)/(340,500)/(980,130)；`test_delayed_and_debounced_arrange_respect_auto_arrange` |
| **Minor**：门控不完整——Float `_on_scale` / Body `set_face` 直接 arrange；toggle off 前排队 job 还跑 | `FloatMonitorPanel._on_scale` 仅 `auto_arrange` 真时 arrange；`BodyPanel.set_face` 仅 `auto_arrange and visible` 才 arrange；`_debounced_arrange` / `_delayed_arrange` 执行时再判 auto | 单元（auto off 调 `_debounced_arrange/_delayed_arrange` 0 次；auto on 各 1 次）；hidden smoke 0 次；既有 UI tests 过 |
| **Minor**：旧 v28/v29 prefs 无 auto_arrange 经 sanitize 变 True → `--no-auto-arrange` 永远被覆盖 | `TkApp(..., auto_arrange=None)` 新默认：None=用 prefs（缺省 True）；`run_ui` 仅显式 `--no-auto-arrange` 时传 `False`，否则传 None → **显式 CLI 优先于 prefs**；未给时用 prefs 的 auto_arrange | hidden smoke：prefs auto=false，`auto_arrange=True` → True；None → False；`test_run_ui...` 静态断言更新；v30 文档加 v32 注 |
| **Minor**：机身窗关闭后 F11 仍走隐藏 panel 的 `cycle_face`，无『未开+F7』提示还有 arrange | `_cycle_body_face` 改以 `window_layout.is_open('body')`（无 wl 时 visible）判定；已关→存 `app.body_face`、同步隐藏 panel `set_face(new, announce=False, save=False)`、状态『机身窗未开…F7…』、保存；重开直接是新面；`set_face` 隐藏不 arrange | 单元 `test_cycle_body_face_closed_panel_uses_store_path`；hidden smoke body 关→F11→front/panel.face front/status；F7 重开 face=front 且回记住位置 (340,500)；原 v29 行为文档补注 |
| **Minor**：`open_all_panels` 吞异常留脏状态（show 抛→layout 记 open、状态说 +2…） | `open_panel` 包 `panel.show()`；异常时若本次 changed 则 `wl.close(key)` 回滚、状态『窗口打开失败：…（exc）』、返回 False；不再计入 n | `test_open_panel_show_failure_rolls_back_and_open_all_counts`：body.show 抛→open False/未 open/状态；open_all==2，`open_ids==(float,controls)`，状态 +2；修好后再 all +1；hidden smoke |

- 复核报告保留在 `_analysis/m97_review_v30.md`（已随 v31 提交）；v30 报告/收口对 `--no-auto-arrange` 优先级的旧措辞在 v32 文档加注更正。

## 3. 证据

### 3.1 隐藏 Tk smoke `_analysis/refs/v32_positions_smoke.py`（真实 TkApp；隐藏 root）
- prefs auto=false + positions float[300,120]/body[340,500]/controls[980,130] + 三面板 open：启动 `auto_arrange=False`，三 panel `_pos` 精确 saved；0.9s 后 `arrange_calls==0`、`_arrange_job is None`、`_pos` 不变（Major 回归）。
- `remember_window_positions()`（隐藏窗）→ `{'float':[300,120],'body':[340,500],'controls':[980,130]}`（geometry 坐标与 saved 一致，无边框偏移）。
- `close_panel('body')` → `open_ids ('float','controls')`；`_on_keypress(F11)` → `body_face front`、`panel.face front`、状态『机身窗未开：显示面 → 正面（F7 开机身窗后生效；宿主三面矢量）』；`open_panel('body')` → visible True、face front、pos (340,500)（记忆位置）。
- 同一 prefs（auto=false）：`TkApp(auto_arrange=True)` → `auto_arrange True`（显式优先）；`TkApp()`（None）→ `False`（用 prefs）。

### 3.2 真实窗口 CUA（v32 位置恢复 + 控制窗新按钮）
- prefs `_analysis/refs/v32_positions_demo_prefs.json`：auto_arrange=false；positions float[1550,10]/body[1550,458]/controls[1550,778]；三面板 open；origin 主题。`run_ui.py --realscreen --float-monitor --body-window --controls-window --prefs-file …` 启动 8s 后 windows：main(33,26,1036,1240)、float(**1557**,10,515,440)、body(**1557**,458,790,312)、controls(**1557**,778,587,658) → 与记忆位置一致（x geometry 1550 + 本机窗口外框 7px 边框偏移；y 相同）；0.9s+ 无 auto 重排（未回到默认右列 x1083）。
- 控制窗截图 `docs/images/k3ii-v32-controls-remember-positions.png`（587×658；sha256 `05A7C39678BB2E9DCB281E5BE5575E8E9AC79891E61CE69C64346458E1744DCB`）：qrow1 4 按钮（含 自动整理：开）、qrow2 5 按钮（含 收起全部面板 + **记住窗口位置**）完整无截断；hint 3 行。
- 说明：真实 CUA 未发系统点击，只验证 prefs 位置恢复后的实际窗口 bounds 与新按钮显示；button `.invoke()` 路径由隐藏 smoke/单元验证。

## 4. 测试计数

- collect **619**（v31 613 +6）；源 def **605**（599+6）；focused **129 passed**；无字体 **124 passed, 5 skipped**。
- 新/增：`test_ui_window_actions.py` +4（delayed/debounced 门控、show 失败回滚+open_all 计数、auto off 恢复位置/auto on 不应用、关闭机身窗 F11 存储路径）；`test_ui_ui_prefs_app.py` +1（remember 读 geometry/rootx→保存→不可见提示）；`test_ui_controls_panel.py` +1（记住位置动作/无能力）；`test_ui_ui_prefs.py` positions 断言扩展。
- 既有 v29 F11 测试同步了新 `is_open` 语义（`window_layout.open('body')` 才走 panel.cycle_face）。

## 5. 诚实边界

- positions 仅在 **auto_arrange=false** 时恢复/应用；auto 开时仍自动排（记忆值保留但不生效）；应用位置用 Tk geometry 坐标（`move`→`geometry('+x+y')`），本机观察窗外的屏幕 x 可能 +7px 边框偏移；负坐标/±100000 允许；恢复不校验屏幕分辨率/多显示器是否仍存在（沿用现有简单屏幕模型）。
- 位置是『记住』的：拖动后需点控制窗 `记住窗口位置` 才更新 `_window_positions`（或由 old saved 保留）；重新打开面板用已记位置；不自动持续跟踪每次拖动；关闭时不自动采样。
- 控制窗 498→587 宽（新增按钮，仍 < body 790/2560 屏）；四窗位置演示中 main 默认在 (33,26) 与右列 (x1557) 不重叠（本机）。
- v32 修复了 reviewer-v30 的 1 Major+4 Minor；residual risks：无 soak、更多 DPI/多屏、旧 prefs 以外格式未穷举；v30 文档旧优先级措辞已加注更正。无固件/镜像/检查点/引擎改动；无图像后处理。

## 6. 文件

- 代码：`k3ii/ui/app.py`、`k3ii/ui/panels.py`、`k3ii/ui/controls_panel.py`、`k3ii/ui/ui_prefs.py`、`run_ui.py`；测试：`tests/test_ui_window_actions.py`、`tests/test_ui_ui_prefs.py`、`tests/test_ui_ui_prefs_app.py`、`tests/test_ui_controls_panel.py`。
- 截图 `docs/images/k3ii-v32-controls-remember-positions.png`；review 报告 `_analysis/m97_review_v30.md`；smoke/prefs `_analysis/refs/v32_*`（ignored）。
## 7. 全量验证（提交前）

- **619 passed, 0 skipped, 1 warning in 345.73 s**（pytest 346.3 / verify_all 19.5 / verify_lv 10.4 / consistency 0.7）；四项 **377.0 s**；AV 148；wrapper **exit 0**（05:38:36–05:44:53）→ `_analysis/m99_gate_full_619.txt`。
- collect 619 / 源 def 605；focused **129 passed**；无字体 **124 passed, 5 skipped**；doc audit 162/162/0；consistency 一致。
- verify_evening/selfcheck/demo/clean-clone 见 `PENTAX-K3II-收口-v32.0-2026-12-19.md` 与推进记录。
