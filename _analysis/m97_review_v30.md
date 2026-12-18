# m97 · v30.0 独立复核报告（reviewer-v30）

> 复核时间：2026-12-19 05:10–05:26（Asia/Shanghai）·只读复核 · 唯一写入本文件。
> 审查对象：**v30.0 提交 `c713583`**（05:21，`v30.0 m97：…`）；对照基线 v29 `6023e87` / `40f70bd`。
> 说明：复核期间工作树已出现**未提交的 v31 WIP**（`hostparams.py`/`realscreen.py`/`test_ui_panel_hostsync.py` + v31 文档/图片 + README/docs 追加）。本报告只对 v30 提交负责，**不评审 v31**；下文的 app/controls/ui_prefs/run_ui 行号在 v30 提交与当前树一致。

## 0. 结论

- **无 Blocker。** v30.0 三个新能力（auto_arrange 开关 + prefs、全部开/关、控制窗按钮）主路径可用；全量 gate 已过（611 passed / 412.06 s，四项 449.0 s，exit 0，`_analysis/m97_gate_full_611.txt`，我阅读日志确认，**未重跑**）；我另跑定向 14 tests passed、`--collect-only` 汇总 611；控制窗截图 sha256 `4ED200C2…7CC` 与文档一致、498×658 且新按钮无截断。
- **1 个 Major、4 个 Minor、若干 Nit**（见 §1）。Major 是 **prefs 里 `auto_arrange:false` 启动恢复后仍会自动整理一次**（`app.py:143` 无门控的 `after(350, arrange_panels)`）；其余为 auto_arrange 门控漏点、旧 prefs 覆盖 `--no-auto-arrange`、F11 在『机身窗曾开又关』场景的状态不一致、`open_all_panels` 吞异常留脏状态。
- 未发现 v24–v29 关键路径被 v30 改动破坏（v30 只动宿主 UI 管理）；未发现把宿主示意说成固件/真机或把隐藏 `.invoke()` 说成真实鼠标输入的过度宣称。

## 1. 逐项发现

### R1 · Major · `auto_arrange:false` 的 prefs 启动恢复仍自动整理一次（持久化开关不生效）
- 位置：`k3ii/ui/app.py:143`（`TkApp.__init__` prefs 恢复段末尾 `self.root.after(350, self.arrange_panels)` 无 `auto_arrange` 门控）；相关 `app.py:134-143`、`app.py:60`。
- 问题：prefs 里 `auto_arrange:false` 且三面板 `open:true` 时，`self.auto_arrange` 确为 False、`open_panel(..., arrange=False)` 也跳过了即时排布，但 350 ms 后这个**无条件** `after` 仍调用 `arrange_panels()`——三只面板被搬到右列/等位置，与文档『关=…不自动重排，窗口保持手动位置』（入口 v30 §0 / 收口 §4.1 / m97 §4）以及该开关的持久化语义矛盾。用户『关掉自动整理 → 重启』后同一次启动内仍被排一次；之后才不再自动跟随。
- 证据（只读隐藏 Tk 复现，root/Toplevel 均 withdraw；临时 prefs `auto_arrange:false`+三面板 open；`auto_capture=False, poll_ms=60000`）：init 后 `auto_arrange=False`, `open_ids=('float','body','controls')`, `arrange_panels` 调用数 **0**；`root.update()` 1.0 s 后调用数 **1**（调用栈 `update→__call__→callit`），`panel._pos` 变为 float `(834,26)`、body `(834,458)`、controls `(834,778)`。磁盘 prefs 仍 `auto_arrange:false`。
- 建议修复（小改）：`__init__` 的恢复后置排布改为 `if self.auto_arrange: self.root.after(350, self.arrange_panels)`；并加一条『prefs auto_arrange=false + 面板 open → 启动后不调 arrange_panels』的测试（fake root 可直接断言 root.afters 为空或 after 回调不触发 arrange）。

### R2 · Minor · auto_arrange 关时仍有 3 条路径会触发 `arrange_panels`（门控不完整）
- 位置 A：`k3ii/ui/panels.py:602-607`（`BodyPanel.set_face` 无条件 `arrange_panels()`；F11 / 面按钮 / `_cycle_body_face` 都走它）。位置 B：`k3ii/ui/panels.py:245-248`（`FloatMonitorPanel._on_scale` 点击 1×/2× 后无条件 `arrange_panels()`）。位置 C：`k3ii/ui/app.py:1098-1106`（`_debounced_arrange` 不检查 `auto_arrange`；`_on_root_configure` 在 toggle 前已排的 160 ms job、以及 `open_panel` 在 toggle 前已排的 350 ms `after`，在切到关后仍会执行）。
- 证据（隐藏 Tk，`auto_arrange=False`，float+body+controls 已开）：`_cycle_body_face(1)` → `arrange_panels` 计数 +1（栈 `_cycle_body_face→cycle_face→set_face`）；`float._on_scale()` → +1（`_on_scale`）；先 `_on_root_configure(None)`（auto=True，排到 job）再 `toggle_auto_arrange()` 置 False，0.5 s 后 `_debounced_arrange` 仍触发 +1。
- 影响：关自动整理后，F11 切面/点浮动缩放会把手动摆好的窗口重新按列排；切开关后 160/350 ms 内残留 job 会使『关』晚一拍仍生效一次。
- 建议：`set_face`/`_on_scale` 的 `arrange_panels` 加 `if getattr(self.app,'auto_arrange',True)` 门控（若认同『用户动作应重排』则至少在开关说明/文档里写明这是例外）；`_debounced_arrange` 开头加 `if not getattr(self,'auto_arrange',True): return {}`；`toggle_auto_arrange` 关时 `after_cancel(self._arrange_job)` 并置 None（`open_panel` 的 350 ms after 建议存句柄或同样在回调内判门控）。

### R3 · Minor · 旧 v28/v29 prefs（无 `auto_arrange` 字段）会静默覆盖 `--no-auto-arrange`，与文档措辞不符
- 位置：`k3ii/ui/ui_prefs.py:28`（默认 `auto_arrange: True`）＋`ui_prefs.py:65-69`（缺字段保持默认）＋`k3ii/ui/app.py:60`（`_pf.get('auto_arrange', auto_arrange)` 永远取到 sanitize 后的 True）；文档 `_analysis/m97_v30_window_actions.md:60` / `docs/…收口-v30.0…md:41` 写『在提供 --prefs-file **且 prefs 有 auto_arrange 时** 由 prefs 覆盖…无 prefs 时 CLI 生效』。
- 证据：v29 风格 prefs（无 `auto_arrange` 键）经 `load_prefs` → `auto_arrange=True`（无 warning）；再走 TkApp 初始化式 `_pf.get(..., auto_arrange=False)` → **True**；隐藏 Tk 实测 `TkApp(..., ui_prefs_path=旧prefs, auto_arrange=False)` → `app.auto_arrange=True`。即只要 `--prefs-file` 指向任何有效 JSON（含缺该字段的旧文件），`--no-auto-arrange` 就完全失效；只有 prefs 文件不存在/坏 JSON 才生效。
- 判断：按 help 的『--prefs-file 中 auto_arrange 优先』可解释为有意，但与上面『且 prefs 有 auto_arrange 时』及『旧 prefs 缺省→True』组合读会误以为旧 prefs 不覆盖 CLI。建议二选一：① 在 `load_prefs` 保留 `raw` 是否有 `auto_arrange` 键（或 `auto_arrange_was_explicit`）只有显式值才覆盖 CLI；② 若维持 prefs 永远优先，改文档为『提供有效 --prefs-file 时（含旧文件默认 True）auto_arrange 一律由 prefs 覆盖，CLI 仅无 prefs 时生效』，并在 `--no-auto-arrange` help 中直接写清。

### R4 · Minor · v29 遗留：机身窗『曾开又关』后 F11 仍走 panel 路径（无 F7 提示，且触发排布）——与文档/隐藏 smoke 覆盖场景不一致
- 位置：`k3ii/ui/app.py:1062-1074`（`_cycle_body_face` 只按 `_panels.get('body')` 是否存在分派，不看 `wl.is_open('body')`/`visible`）；`close_panel` 只 `hide()` 不删 `_panels` 对象（`app.py:1173-1197`）。
- 证据（隐藏 Tk，`auto_arrange=False`，先开 float+body 再 `close_panel('body')`）：F11 → `body.face=front`、`body.visible=False`、`open_ids=('float',)`（未重开机身窗），`arrange_panels` 却 +1，状态栏是『机身窗：显示面 → 正面（宿主三面矢量；非六面/非贴图）』，**没有** v29 入口 §0 承诺的『机身窗未开：显示面 → …（F7 开机身窗后生效）』提示。v29 隐藏 smoke 报告写『关掉并 **pop 掉** body 面板后 F11』（m96 报告行 36），但真实 `close_panel` 不 pop，所以 smoke 没覆盖真实关闭路径；`tests/test_ui_ui_prefs_app.py` 的 `_cycle_body_face` 测试只用空 `_panels`，同样绕过。
- 影响：功能结果仍会存面（F7 重开生效），但状态文案不符、且关闭的机身窗仍导致其它窗口被重排（叠加 R2）。建议 `_cycle_body_face` 以 `wl.is_open('body')`（或 panel.visible）为准；仅当机身窗确实打开时走 `cycle_face`，否则走『存 app.body_face + F7 提示』分支。

### R5 · Minor · `open_all_panels` 吞掉异常，`window_layout` 已标 open 但面板没显示（状态不一致 + 状态栏误报）
- 位置：`k3ii/ui/app.py:944-965`（`try: if self.open_panel(key, arrange=False): n+=1 except Exception: pass`）＋`app.py:1145-1146`（`changed = wl.open(key)` 在 `panel.show()` **之前**）。
- 证据（fake app，`body` 的 `show()` 抛 `RuntimeError('Tk build failed')`，其余正常；auto=False）：`open_all_panels()` 返回 **2**，`wl.open_ids()=('float','body','controls')`，`visible={'float':True,'body':False,'controls':True}`，状态栏『已打开全部宿主窗口（+2；自动整理关：可点整理窗口）』；随后 `all_btn` 文案按 wl 显示『收起全部面板』。
- 影响：仅当 Tk 建窗抛异常时出现；新代码把原来会抛出的错误吞掉，状态与可见性不一致，且提示说『已打开全部』。建议 except 里回滚 `wl.close(key)`（或 `open_panel` 把 `wl.open` 放到 `show` 成功之后）+ 记录/状态栏报错；不要裸 `pass`。类似 `except: pass` 也见于 `open_all_panels` 的 `arrange_panels`（app.py:956-959），可接受但没有错误信号。

### R6 · Minor（测试质量）· 新增测试对上述路径有盲区；`--no-auto-arrange` 只有文本 grep
- `tests/test_ui_window_actions.py:104-108` 的 `test_run_ui_no_auto_arrange_flag_static` 只断言字符串存在（`--no-auto-arrange` 与 `auto_arrange=not getattr(...)` 文本），没有 parser/实参级测试——若 flag dest 或传参被改错仍绿。
- `test_auto_arrange_gates_root_configure_and_toggle_saves`（:53-77）只测 `_on_root_configure` 当次是否排 after、以及 toggle 落盘；**未测** ① prefs 恢复 auto=false 的 `after(350)`（R1 正因此漏网）、② `_debounced_arrange` 触发时再判门控/切关后 pending job（R2C）、③ F11/scale 的 arrange（R2A/B）、④ 旧 prefs 与 `--no-auto-arrange` 的优先级（R3）。隐藏 smoke 也是默认 auto=True 起、toggle 关→开，未做『auto=false 重启恢复』。
- 建议补 4 条小测试：fake root 排进队列后手动执行 `root.afters[-1][2]()` 看 auto=false 是否不调 arrange；`toggle_auto_arrange` 后执行旧 job；prefs(auto=false, open 三面板) 的全 `TkApp.__init__` 隐藏 smoke（或把 143 的 after 用 fake root 断言）；`argparse` 级 `--no-auto-arrange --prefs-file old.json` 的生效断言。

### Nit / 文档与证据
- **N1**：`run_ui.py:122-123` 的 `--no-auto-arrange` help 写『关后**仅**手动『整理窗口』/F10 才重排』，在 R1/R2 修好前不成立（启动恢复、F11、浮动缩放、pending job 也会排）；建议随 R1/R2 修复或改措辞。
- **N2**：v30 提交 `c713583` 的 `docs/PENTAX-K3II-收口-v30.0-2026-12-19.md:35` 仍留 `__DOCGATE__` 占位（同表 verify/selfcheck/demo 已填；`_analysis/m97_clean_clone_v30_final.md` 在 05:23 才出现，提交时引用尚不存在）。属收口后补，非功能问题，但 v30 提交时点文档未闭合；建议在下一 doc 提交填上并删占位（当前工作树该行仍是 `__DOCGATE__`）。
- **N3**：『v30 四窗 origin CUA 无叠 / bounds』只见于 m97/入口/收口三处叙述，仓库里没有对应原始 `getWindows` 输出/日志（截图只有 controls 窗口一张，sha 已核）；无法从落盘证据独立复核四窗 bounds。建议把 bounds 原文落 `_analysis/` 一文件（下同 v24–v29 若也未落盘）。
- **N4**：本次未重跑全量 gate / verify / clean-clone（lead 提醒不要重复跑）。gate 日志 hash/时间：`_analysis/m97_gate_full_611.txt` 596 B，05:17:37 wrapper exit 0，611 passed/412.06 s/四项 449.0 s/AV 148——与文档一致；`verify_evening`（2290 B）与 selfcheck/demo 日志也在，但我只读了 gate 摘要。

## 2. 对 v30 新代码意见（正面）

- 新 API 形态干净：`toggle_auto_arrange/open_all_panels/close_all_panels` 都是宿主 UI 状态、无固件/镜像/检查点/引擎写入；`ui_prefs_snapshot` 增 `auto_arrange` 布尔，`sanitize_prefs` 严格 `isinstance(bool)`（int 0/1、'false'、None、[] 都回退 True+warning，已核对测试与实现）；`prefs_to_layout_kwargs` 不受影响。
- `open_panel` / `close_panel` 的 changed 后新增 `_refresh_controls_panel()` 覆盖了『主窗按钮/F6–F8/全部按钮』各入口的 `all_btn` 文案同步；`_refresh_controls_panel` 自带 try/except，对无控制窗/无 Tk 的 fake 安全；`destroy()` 把 `auto_btn/all_btn` 置 None 并安全 refresh。
- `_act_toggle_all` 的『有开→全关/无开→全开』分支、`_on_auto_arrange` 的无能力状态栏兜底、以及 `open_all_panels` 的 `arrange=False` + 统一排一次（auto 开）/不排（auto 关）与文档一致；定向 14 tests passed（我本机跑 4 个 v30 相关测试文件，`-p no:cacheprovider`，14 passed）。
- `open_all_panels` 是运行期从控制窗调用（主窗已映射、`show()` 后 `update_idletasks` 已做），因此不复制 `open_panel` 的 `after(350)` 一般无碍；但若未来在 mainloop 前调用它，会缺一次『映射后重排』。属残留风险，非当前缺陷。

## 3. v24–v29 关键路径回归抽查（只读）

- `window_layout.py` / `app.arrange_panels`：右列→左列→下方→兜底 + gap 8→≥3 / margin 4→≥2 自适应与 v26 描述一致；v30 未改该文件。未发现新回归。
- `panels.py` Float/Body（单面 face、BODY_FACE_CANVAS、镜像/肩屏按面、点选、主题、prefs）：v30 未改；唯一相关问题是 R4（v29 遗留的关闭后 F11 分派）与 R2（set_face/_on_scale 未按 auto_arrange 门控）。
- `controls_panel.py`：新按钮放在 qrow1/qrow2 尾部、498×658 截图中完整；`refresh` 的文案/状态随 app.window_layout 与 auto_arrange 同步（新增 refresh 调用点已覆盖 open/close/全部/自动整理）；拨盘/对焦/主题/整理路径未改。
- `keybindings.py` 12 行（F5–F11、[ ] , .、Ctrl+R）与 `compact_hint` 无 v30 改动；F10 整理不受 `auto_arrange` 门控（`arrange_windows` 无条件），符合文档。
- `ui_theme.py` 重着色、`ui_prefs.py` 原子写（`.tmp`+`os.replace`、坏 JSON 回退）、`body_view.py`、`hostparams.set_value/panel_overrides`、`realscreen` Control Panel 宿主联动：v30 未改这些文件；抽查未发现 v30 引入的回归（v31 WIP 正在改 hostparams/realscreen，不在本报告范围）。
- v30 diff 仅 `app.py / controls_panel.py / ui_prefs.py / run_ui.py` + 测试与文档；无固件/镜像/检查点/引擎文件被改。

## 4. 诚实边界 / 过度宣称检查

- 未发现把宿主 Tk 窗口/宿主示意值说成固件/真机/GFX 真实窗口系统：入口/收口/m97 §4 都写『仅宿主窗口管理；不改固件/镜像/检查点/引擎；无图像后处理』。
- 输入证据口径诚实：m97 §2.2 明确『未发系统输入点击真实控制窗（按钮由隐藏 Tk `.invoke()` 验证）；CUA 截图仅证实真实窗口尺寸/内容未溢出』；v24–v29 文档也写『真实输入证据为 CUA 只读截图/窗口清单；未发送自动系统鼠标；外部真实输入见 v23 m80』。与 lead 给的口径一致，**不误判为过度宣称**。
- 截图核对：`docs/images/k3ii-v30-controls-window-origin.png` SHA256=`4ED200C268FC068FA9185BC65BB71741E7421F75C667043FB0EB0D5247A677CC`、498×658；实看无截断：qrow1 4 按钮 + qrow2 4 按钮，『自动整理：开（点此切换）』『收起全部面板』完整，快捷键 3 行。

## 5. 残留风险 / 未核实

- 未操作桌面、未发系统输入：无法独立复核 v30 四窗 CUA bounds（N3），也未验证真实鼠标对 auto_btn/all_btn 的回调（依赖隐藏 `.invoke()` smoke 的记录）。
- `open_all_panels` 在 auto=True 下的一次性排布只在 fake/文档路径验证，未在真实窗口量过新开 float/body 的最终 bounds 是否无叠（CUA 四窗是启动时 `--float-monitor/--body-window/--controls-window` 或 prefs 的路径，不等于 all_btn）。
- 未穷举 2560×1440 以外分辨率/DPI/主题/多显示器（沿用 v24–v29 边界与文档声明）；未验证面板手动拖动（无持久化坐标，本就不支持）。
- 工作树在复核后段已进入 v31（hostparams/realscreen/test_ui_panel_hostsync + v31 文档），本报告 findings 以 `c713583` 为准；若 v31 合并时改了 auto_arrange 相关行号/逻辑，请以最终树重查 R1–R5。
- 未重跑全量 gate/verify（按要求）；只跑了 v30 相关 4 个测试文件（14 passed）和 `--collect-only`（61 文件合计 611，于 v30 树）。

## 6. 最小复现（供 lead 取舍；均可只读/隐藏 Tk）

1) R1：隐藏 Tk（`tk.Tk`/`tk.Toplevel` 子类 `withdraw()`）→ 临时 prefs `{'version':1,'auto_arrange':False,'panels':{'float':{'open':True},'body':{'open':True},'controls':{'open':True}}}` → `TkApp(..., auto_capture=False, poll_ms=60000, ui_prefs_path=prefs)` → `root.update()` 循环 1 s → 观测到 `arrange_panels` 被调 1 次（after 350）。
2) R2：同上但 `auto_arrange=False`（无 prefs）并开三面板 → 调 `app._cycle_body_face(1)` 或 `app._panels['float']._on_scale()`，`arrange_panels` 各 +1；或 auto=True 时 `_on_root_configure(None)` 排 job 后立即 `toggle_auto_arrange()`，0.5 s 内 `_debounced_arrange` 仍执行。
3) R3：`load_prefs(v29_style_prefs_without_auto_arrange)` 得 `auto_arrange=True`；`TkApp(..., auto_arrange=False, ui_prefs_path=旧prefs).auto_arrange` 为 True。
4) R4：`open_panel('float'); open_panel('body'); close_panel('body'); _cycle_body_face(1)` → `body.visible=False`、`open_ids=('float',)`、`arrange_panels` +1、状态栏无『F7』。
5) R5：fake `_ensure_panel` 使 `body.show()` 抛异常 → `open_all_panels()` 返回 2 而 `open_ids()` 含 body；`visible['body']=False`；状态栏『已打开全部宿主窗口（+2…）』。

（报告完）
