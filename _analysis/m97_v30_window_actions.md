# m97 · v30.0 GFX 对标窗口显示：自动整理开关 + 全部开/关窗口 + prefs auto_arrange

> 日期：2026-12-19 凌晨场（05:07–05:1x，Asia/Shanghai）；goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`；基线 v29.0 `40f70bd`/`6023e87`（607 tests）。
> 仍为宿主窗口管理/显示功能：只改宿主 Tk 面板的自动/手动排布和显示开关，不碰固件/镜像/检查点/引擎；无图像后处理。

## 0. 一句话

窗口管理再补三件：① **自动整理开关** `auto_arrange`（默认开）：关后主窗移动/缩放（`<Configure>`）和开面板都不自动重排窗口；手动 `整理窗口`/F10 始终可用；控制窗新按钮 `自动整理：开/关（点此切换）`、CLI `--no-auto-arrange`、prefs JSON `auto_arrange` 持久化（旧 prefs 缺省→true）。② **全部开/关**：`close_all_panels()` 收起全部已开面板（只隐藏可重开）/`open_all_panels()` 打开全部三面板；控制窗按钮自动换文案 `收起全部面板`↔`打开全部面板`（`all_btn`）；状态栏反馈（`已收起全部宿主面板（N 个；可再开或 F6/F7/F8）`/`已打开全部宿主窗口（+N；自动整理…）`）。③ 控制窗工具区两行仍装得下（498×658；原 450×658 +面/主题/全部按钮），四窗 v30 实测无重叠。测试 607→**611**（+4：`test_ui_window_actions.py` 3 + controls_panel 1）；隐藏 smoke 与真实 CUA 截图。

## 1. 实现

### 1.1 偏好（`ui_prefs.py`）
- `default_prefs` 增 `"auto_arrange": True`；`sanitize_prefs` 严格 bool（int/str/None 等回退 True+warning）；docstring 更新。旧 v28/v29 prefs 无该字段→默认 True（兼容）。
- `ui_prefs_snapshot` 增 `auto_arrange`；`prefs_to_layout_kwargs` 不变。

### 1.2 TkApp（`app.py`）
- `TkApp(..., auto_arrange=True)`；prefs loaded 时 `auto_arrange = _pf.get("auto_arrange", auto_arrange)`；`self.auto_arrange=bool(...)`。
- `_on_root_configure`：`if not getattr(self,"auto_arrange",True): return`（自动整理关时主窗 Configure 不调度/不取消已有 after）。
- `open_panel`：`if arrange and getattr(self,"auto_arrange",True): arrange_panels + after(350)` → 关后开面板只 show、不自动重排（窗口位置由 Tk 默认/用户手动整理）；`arrange_windows()`/F10 始终无条件 `arrange_panels`。
- `toggle_auto_arrange()`：翻转、`_save_ui_prefs()`、`_refresh_controls_panel()`、状态栏『宿主窗口自动整理：开/关（主窗移动/缩放/开面板时自动重排/不重排；手动「整理窗口」始终可用）』，返回新值。
- `open_all_panels()`：按 WINDOW_ORDER 对未开者 `open_panel(key, arrange=False)`；自动整理开时统一 `arrange_panels()` 一次；状态栏『已打开全部宿主窗口（+N；自动整理/自动整理关：可点整理窗口）』；返回新开数。
- `close_all_panels()`：遍历 `wl.open_ids()` → `close_panel`（隐藏可重开）；状态栏『已收起全部宿主面板（N 个；可再开或 F6/F7/F8）』或『收起全部面板：当前没有已开面板』；返回收起数。
- `open_panel`/`close_panel` changed 后加 `_refresh_controls_panel()` → 控制窗 `all_btn` 文案跟随；`_refresh_controls_panel` 已存在，安全。

### 1.3 ControlsPanel（`controls_panel.py`）
- 新 `auto_btn`（qrow1）与 `all_btn`（qrow2）；`refresh` 更新：`自动整理：开/关（点此切换）`（读 app.auto_arrange）；`收起全部面板`（有开）/`打开全部面板`（无开）；初始化 None，destroy 清 None。
- `_on_auto_arrange` → `app.toggle_auto_arrange()`，无能力→状态栏说明 False；`_act_toggle_all`→有开调 `close_all_panels`、无开调 `open_all_panels`，无能力→说明 False。

### 1.4 CLI（`run_ui.py`）
- 新 `--no-auto-arrange`（store_true）：传 `auto_arrange=not getattr(args,"no_auto_arrange",False)`；docstring 示例/help 说明默认开/关后仅手动；prefs 文件中的 auto_arrange 优先（同 ui_theme 等）；prefs help 文案加 auto_arrange。

## 2. 证据

### 2.1 隐藏 Tk smoke `_analysis/refs/v30_window_actions_smoke.py`（真实 TkApp；隐藏 root）
- 初始四面板 open：auto_arrange True，控制窗 auto_btn『自动整理：开（点此切换）』/all_btn『收起全部面板』/prefs auto True。
- `auto_btn.invoke()` → False；btn→『自动整理：关（点此切换）』；prefs auto_arrange=False；状态栏『宿主窗口自动整理：关（主窗移动/缩放/开面板时不重排；手动「整理窗口」始终可用）』；`_arrange_job=None; _on_root_configure(None)` → 仍 None（不调度）。
- 再 invoke → True；prefs=True；`_on_root_configure(None)` → `_arrange_job` 被设置（自动整理恢复）。
- `all_btn.invoke()`（全部开着）→ open_ids=()；float/body/controls visible 全 False；btn→『打开全部面板』；prefs 三面板 open False；状态『已收起全部宿主面板（3 个；可再开或 F6/F7/F8）』。
- 再 invoke → open_ids=(float,body,controls)；visible 全 True；btn→『收起全部面板』；prefs open 全 True；状态『已打开全部宿主窗口（+3；自动整理）』。

### 2.2 真实窗口 CUA（v30，origin，四窗全开）
- bounds：main (33,26,1036,1240)；float (1083,10,515,440)；body (1083,458,790,312)；controls (1083,778,498,658) → main right1069→x1083 gap14；列内 y/gap 8；bottom1436≤1440；无重叠。
- 控制窗截图 `docs/images/k3ii-v30-controls-window-origin.png`（498×658；sha256 `4ED200C268FC068FA9185BC65BB71741E7421F75C667043FB0EB0D5247A677CC`）：qrow1 `抓一帧 / 恢复手册示例（全部 16 项）/ 整理窗口 / 自动整理：开（点此切换）`；qrow2 `浮动屏幕窗 开/关 / 机身窗 开/关 / 界面配色：origin（点此切换）/ 收起全部面板`；快捷键 3 行（F5..F11 + 前/后拨轮 + Ctrl+R）；无控件截断。控制窗从 450→498 宽（仍列内 max body 790）；高仍 658。
- 说明：v30 新增 `auto_arrange` 开关与全部按钮；未发系统输入点击真实控制窗（按钮由隐藏 Tk `.invoke()` 验证）；CUA 截图仅证实真实窗口尺寸/内容未溢出。

## 3. 测试（新增/更新）

| 文件 | 数量 | 内容 |
|---|---|---|
| `tests/test_ui_window_actions.py`（新） | 3 | ① fake root `_on_root_configure` 在 auto on 时调度/取消；off 不调度；toggle 落盘/状态/刷新/恢复；② fake panels `open_all_panels`（auto off 不排；auto on 排一次；全开再开 n=0 仍重排）、`close_all_panels`（隐藏、状态、空）；③ run_ui `--no-auto-arrange` 静态。 |
| `tests/test_ui_ui_prefs.py`（更新） | 4 | `_custom` auto_arrange False；默认 True；严格 bool/非法回退+warning。 |
| `tests/test_ui_ui_prefs_app.py`（更新） | 4 | snapshot/save 含 auto_arrange；其余断言同步。 |
| `tests/test_ui_controls_panel.py`（更新） | 3（+1） | FakeApp auto/all stubs；新测 `_on_auto_arrange`、`_act_toggle_all`（无开→open_all；有开→close_all）、无能力 False+状态。 |
| 既有 UI/全部 | 607→**611** | collect 611，源 def 597；focused **121 passed**；无字体 **116 passed, 5 skipped**。 |

## 4. 诚实边界

- `auto_arrange` 只管 **自动** 排布：关后主窗移动/缩放与开新面板不自动排（新面板先按 Tk/系统默认位置），手动 `整理窗口`/F10 始终有效；开时恢复 v24–v29 的自动跟随。只持久化 bool 到宿主 UI 偏好（prefs 文件存在时）。
- 全部开/关：`close_all_panels` 只 hide（不销毁）；`open_all_panels` 打开三只宿主面板；不影响主窗/屏幕/参数/主题；auto_arrange 关时 open_all 不自动排（可能需按整理窗口）。
- `--no-auto-arrange` 在提供 `--prefs-file` 且 prefs 有 auto_arrange 时由 prefs 覆盖（与 ui_theme/body_theme 相同优先级）；无 prefs 时 CLI 生效。旧 prefs 无 auto_arrange→True。
- 控制窗变宽 450→498（两行按钮仍完整显示；hint 3 行；高 658）；四窗/小屏边界沿用现有自适应；未做持久化面板坐标/拖动锁定；无图像后处理/光学/音频/六面；未改引擎/镜像；未跑 soak。

## 5. 文件/验证

- 代码：`k3ii/ui/app.py`、`k3ii/ui/controls_panel.py`、`k3ii/ui/ui_prefs.py`、`run_ui.py`；测试：`tests/test_ui_window_actions.py`（新）、`tests/test_ui_controls_panel.py`、`tests/test_ui_ui_prefs.py`、`tests/test_ui_ui_prefs_app.py`。
- 截图：`docs/images/k3ii-v30-controls-window-origin.png`；脚本 `_analysis/refs/v30_window_actions_smoke.py`（ignored）。
## 5.1 v32 修正（reviewer-v30 复核后）

- review `_analysis/m97_review_v30.md`（无 Blocker/1 Major/4 Minor）；v32 已逐项修复：init after350 auto 门控（Major）、Float/Body/`_debounced_arrange` 门控、`--no-auto-arrange` 显式优先 prefs（本节/收口的旧『prefs 覆盖 CLI』措辞作废）、关机身窗 F11 存储路径、open_panel show 失败回滚。详见 `m99_v32_positions_reviewfix.md` §2 与 v32 入口/收口。

## 6. 全量验证（提交前）

- **611 passed, 0 skipped, 1 warning in 412.06 s**（pytest 412.9 / verify_all 22.8 / verify_lv 12.2 / consistency 1.1）；四项 **449.0 s**；AV 148；wrapper **exit 0**（05:10:08–05:17:37）→ `_analysis/m97_gate_full_611.txt`。
- collect 611 / 源 def 597；focused **121 passed**；无字体 **116 passed, 5 skipped**；doc audit 162/162/0；consistency 一致。
- verify_evening/selfcheck/demo/clean-clone 见 `PENTAX-K3II-收口-v30.0-2026-12-19.md` 与推进记录。
