# m99 · v32.0 复核 addendum（reviewer-v30，只读）

> 复核时间：2026-12-19 05:42–05:50（Asia/Shanghai）。对象：**未提交 v32 工作树**（HEAD `f07577f` v31 clean-clone；v32 改动读自 `git diff`：app/panels/controls_panel/ui_prefs/run_ui + tests + docs）。
> 只读：唯一写入本文件。未改产品/测试/文档；未跑全量 gate（在跑）。我跑了 v32 相关 4 个测试文件 **20 passed**（`-p no:cacheprovider`）、`--collect-only` **619**（71 文件合计）与隐藏 Tk（root+Toplevel 均 withdraw）复现；截图 587×658 SHA256 `05A7C396…4DCB` 与文档一致。

## 0. 结论

- **无 Blocker、无 Major。** reviewer-v30 的 1 Major + 4 Minor **逐项确认已修**（见 §1）；v32 `positions` 主路径（记住→prefs→auto 关恢复、auto 开不应用）经隐藏 Tk 复验正确。
- 新发现 **2 个 Minor**（均为 positions 的边界/文案）**: ① 无 `--prefs-file`（或写失败）时点『记住窗口位置』仍提示『写入偏好 positions…重启/重开恢复』；② 记住时用「当前可见面板」整体替换 `_window_positions`，会抹掉本次不可见面板此前记下的位置。另有 1 个测试覆盖 Nit。
- 未复审 v32 之外的 v31 内容（已随 `88d117b`/`f07577f` 提交、上轮 gate 613 passed）；v32 只动宿主 UI 文件，未碰固件/镜像/检查点/引擎。

## 1. 对 reviewer-v30 五项修复的逐项确认

| # | 项 | 代码位置（当前树） | 结论 / 证据 |
|---|---|---|---|
| ① | init after350 / `_delayed_arrange` / `_debounced_arrange` auto 门控 | `app.py:143-147`（`if auto_arrange: after(350, _delayed_arrange)`，`_delayed_arrange` 1162-1172 再验 `_closed`/auto）；`_debounced_arrange` 1148-1160 同样再验 auto；`open_panel` 1240-1245 改 `after(350, _delayed_arrange)` | **已修**。隐藏 Tk：prefs `auto_arrange:false`+positions 三面板 open → init 后 0.9 s 内 `arrange_panels` **0 次**、三 `_pos` 保持 (300,120)/(340,500)/(980,130)；`test_delayed_and_debounced_arrange_respect_auto_arrange` passed。 |
| ② | Float `_on_scale` / Body `set_face` 门控 | `panels.py:246`：`if callable(arr) and getattr(self.app,'auto_arrange',True)`；`panels.py:603`：再加 `and getattr(self,'visible',False)` | **已修**（代码核对：auto=False 时两者都不调 `arrange_panels`；`_cycle_body_face` 关闭分支调 `set_face(..., announce=False, save=False)` 时 visible=False 也不排）。注：这两处新门控无专门单测（见 §3）。 |
| ③ | `TkApp(auto_arrange=None)` + run_ui 显式 `--no-auto-arrange` 优先 prefs | `app.py:46`（默认 `None`）、`61-63`（仅 `None` 才取 prefs）、`96`（None→True）；`run_ui.py:214`（flag→`False`，否则 `None`） | **已修**。隐藏 Tk：prefs auto=false → `TkApp()`（None）得 False（用 prefs）；`TkApp(auto_arrange=True)` 得 True（显式优先）；旧 prefs 缺字段时显式 False 也生效（`auto_arrange is None` 才读 prefs）。 |
| ④ | `_cycle_body_face` 按 `window_layout.is_open('body')` 的存储路径 + 隐藏 panel 同步 | `app.py:1102-1135`（`wl.is_open('body')`→panel.cycle_face；否则存 `app.body_face`、`panel.set_face(new, announce=False, save=False)`、status『机身窗未开…F7…』）；`set_face` 的 arrange 加 auto+visible 门控 | **已修**。隐藏 Tk（auto=false，先开三面板→`close_panel('body')`→F11）：`body_face=front`、`panel.face=front`、状态『机身窗未开：显示面 → 正面（F7 开机身窗后生效；宿主三面矢量）』；`open_panel('body')` → visible True、face front、pos (340,500)。`test_cycle_body_face_closed_panel_uses_store_path` passed。 |
| ⑤ | `open_panel show` 失败回滚 | `app.py:1209-1219`：`try: panel.show() except Exception as exc: if changed: wl.close(key); _set_status('窗口打开失败：…'); return False`；`open_all_panels` 不再计入 n | **已修**。`test_open_panel_show_failure_rolls_back_and_open_all_counts` passed（body.show 抛→open False、不 open、状态；open_all==2、open_ids=(float,controls)、状态 +2；修复后 all +1）。 |

## 2. v32 `positions` 审查

- **实现正确性（复核通过）**：`ui_prefs.py:29` `default_prefs.positions={}`；`71-87` 校验（dict；仅 float/body/controls；`[x,y]` 非 bool 整数 ±100000；逐项忽略+warning；非对象 warning）；`app.py:52-63` 启动加载；`ui_prefs_snapshot` 写 positions（仅三键）；`remember_window_positions`（989-1021）用 `top.geometry()` 的尾部 `+x+y`（regex `([+-]\d+)([+-]\d+)$`，否则 `winfo_rootx/y`；只取 `top is not None and panel.visible`；越界 ±100000 丢弃）；`open_panel`（1233-1238）仅 `auto_arrange` 假时 `panel.move(x,y)`。
- **隐藏 Tk 复验**：prefs auto=false + positions {float[300,120],body[340,500],controls[980,130]} + 三面板 open → init `_pos` 三个精确等于 saved；0.9 s 无 arrange；`remember_window_positions()` 返回同一组并写回磁盘（无 warning）；F11 关闭 body 后重开仍在 (340,500)；`auto_arrange=True` 显式覆盖 prefs=false。`sanitize_prefs` positions 正/负/非法测试通过；`collect=619`；截图 587×658、SHA 匹配。
- **Minor A · 无 prefs 时『记住』的成功文案不实**：`app.py:1018` 调 `_save_ui_prefs()` 但**丢掉了返回值**，1019 无条件提示『…（写入偏好 positions；自动整理关时重启/重开恢复）』。未传 `--prefs-file` 时 `_save_ui_prefs()` 必为 False（写失败/<路径只读>同理）：隐藏 Tk（`ui_prefs_path=None, auto_arrange=False`）`remember_window_positions()` → `{'float': [260,260]}`，状态栏仍称『写入偏好 positions…重启/重开恢复』；实际只写内存、重启不恢复。文档入口 §1『点 … → 状态栏…并写 prefs positions』也未写『需 --prefs-file』。建议：无 `ui_prefs_path` 时文案改『仅本次会话（未配置 --prefs-file，不落盘）』，或 `ok = self._save_ui_prefs()` 为 False 时报『保存失败/未配置偏好』；文档注明按钮在无 prefs 时仅内存。
- **Minor B · 记住时整表替换会丢掉不可见面板的旧位置**：`app.py:1017` `self._window_positions = out`（out 只含当前 visible 的面板）。例：三面板都在 → 记住；`close_panel('body')` → 只开 float/controls 时再点记住 → 磁盘/内存 positions 只剩 float/controls，body 旧坐标被删；下次 auto 关开 body 无位置可恢复。文档只写『无可见面板不改旧值』，未写部分可见会覆盖。若意图是『整组快照』请写明；否则建议 `cur = dict(self._window_positions); cur.update(out); self._window_positions = cur`（或保留不可见的键）。
- 其他（非缺陷，残留）：positions 只在点按钮时采样（不自动跟踪拖动/关闭不采样；文档已写）；auto 开时不应用但旧值保留（文档已写）；不校验屏幕/多屏；geometry 坐标本机 x 有 ~7px 外框偏移（文档已写、CUA y 一致）；`remember` 读 `top.geometry()` 若窗口尚未映射可能拿到 1x1+0+0（正常点按钮时已映射）。

## 3. 测试/文档 Nit 与残留风险

- **N1（测试）**：`FloatMonitorPanel._on_scale` 与 `BodyPanel.set_face` 的新 auto 门控没有专门单测（`test_ui_window_actions.py` 只覆盖 `_debounced_arrange/_delayed_arrange`；v32 隐藏 smoke 的 arrange 计数在第 2 步打印，之后 F11/重开不再量 arrange）。建议补两条 fake app 小测（auto=False 时 `_on_scale()`/`set_face()` 不调 `arrange_panels`，auto=True 且 visible 时调）；`--no-auto-arrange` 仍只有 `run_ui.py` 文本 grep 断言（`:105-109`），可补 argparse/构造级测试。
- **N2（文档）**：`run_ui.py` help 与 v30 入口/收口『--prefs-file 中 auto_arrange 优先』已在工作树文档加 v32 更正（显式 `--no-auto-arrange` 优先）；`m97_review_v30.md` 是 v30 时点报告，不追改。v32 收口仍为占位（gate 在跑），属正常。
- **未独立复核**：v32 真实 CUA 的 4 窗 bounds 仅文档叙述（截图 587×658/sha 我核过）；未发系统输入；多屏/DPI/极小屏未穷举；`open_panel` show 失败后若 `panel.visible` 已在 show 中置 True（部分失败）回滚不会复位可见标志——边缘，未复现。
- 我未跑 v32 全量 gate/verify/clean-clone；等 gate 记录出来后以 `_analysis/m99_*` / 收口为准。`collect-only=619` 已确认。

（addendum 完）
