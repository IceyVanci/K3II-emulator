# PENTAX K-3 II 固件模拟器 · 收口 v28.0（2026-12-19 凌晨场 · GFX 对标窗口显示：宿主窗口偏好/持久化恢复）

> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；持续到 11:30、不早停）。goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`（rev3；objective=v23 收口 + v24+ 窗口显示至 11:30）。
> 计划 [自主长程计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)；记录 [自主推进 v24.0](PENTAX-K3II-自主推进-v24.0-2026-12-19.md)；入口 [v28.0](PENTAX-K3II-当前入口-v28.0-2026-12-19.md)；报告 `_analysis/m94_m95_v28_ui_prefs.md`；上一段 [收口 v27.0](PENTAX-K3II-收口-v27.0-2026-12-19.md)（`5d9cbcc`；596 tests）。

## 0. 一句话

新增可选 `--prefs-file PATH`：**宿主窗口偏好 JSON**（ui_theme/body_theme/三面板 open/float Pin+scale）启动读取、状态变化与关闭时原子保存；`ui_prefs.py` 纯逻辑做严格校验、坏文件/未知值安全回退+警告、临时文件+`os.replace` 原子写；隐藏 Tk smoke 验证保存→重启恢复 daylight+studio+三面板+Pin+2×/960×640，真窗只传 `--prefs-file` 恢复四窗（daylight+studio，CUA 无重叠，3 张截图）；不传则完全不读写（v27 行为不变）。测试 596→**603**（+7）。只存宿主 UI 状态，不存固件/镜像/检查点/宿主参数/屏幕内容。

## 1. 交付

### 1.1 `k3ii/ui/ui_prefs.py`（新，纯逻辑无 Tk）
- `PREFS_VERSION=1`、`BODY_THEMES=("dark","studio")`（与 body.theme_names 守卫相等）、`PANEL_IDS=("float","body","controls")`（与 WINDOW_ORDER 相等）。
- `default_prefs()`（origin/dark/三面板关/float 1×未置顶）；`sanitize_prefs(raw, body_themes)` → 规范副本+warnings（非 dict/版本/未知主题/非布尔/scale 非严格 int/panels 非对象等逐项回退；未知键忽略；不抛）；`prefs_to_layout_kwargs(prefs)`。
- `load_prefs(path)` → `(prefs,warnings,loaded)`（缺失→默认[]False；坏 JSON/读失败→默认+警告 False；可解析→sanitize loaded True）。
- `save_prefs(path,prefs)` → `(ok,warnings)`（sanitize→mkdir parents→`<name>.tmp` UTF-8 排序缩进→`os.replace`；失败清 tmp 返回 False+warnings；空路径 False）。

### 1.2 TkApp / panels / CLI
- `TkApp(..., ui_prefs_path=None)`：`__init__` 开头加载；loaded 时 prefs 的 ui_theme/body_theme 覆盖传入值（优先于 `--ui-theme/--theme`，help 明示）；`WindowLayout(**prefs_to_layout_kwargs)`；初始主题应用后 `_restoring_prefs=True` 下按 open_ids 调 `open_panel(key, arrange=False)`，恢复后 `after(350, arrange_panels)`；有 warnings 状态栏提示。
- `ui_prefs_snapshot()` / `_save_ui_prefs()`（无 path/恢复中→False；异常安全；警告记录）；`open_panel`/`close_panel` changed 后、`cycle_ui_theme` 后、`TkApp.close()` 开头保存；FloatPanel `_on_pin`/`_on_scale` 与 BodyPanel `_on_theme`（同时同步 `app.body_theme`）后保存。
- `run_ui.py` 新 `--prefs-file PATH`（default None），docstring 示例/help 说明优先级/范围/默认不落盘；TkApp 透传 `ui_prefs_path`。

## 2. 证据

- 隐藏 Tk smoke `_analysis/refs/v28_prefs_smoke.py`：保存（open 三面板→pin invoke→scale invoke→theme cycle→body theme invoke）逐项落盘；重启恢复 `daylight/studio/('float','body','controls')/pinned True/scale 2`、panels keys 三只、float visible、按钮文本/Pin topmost=1、root bg #f2ede2/controls summary #bf4e12、body.theme studio/caption studio、送帧后 float canvas **960×640**、body canvas studio bg；坏 JSON → origin/dark/无面板/warnings+状态栏警告。
- 真窗 CUA：`run_ui.py --realscreen --prefs-file _analysis/refs/v28_prefs_demo.json`（仅 prefs，无面板/主题 flags）→ 四窗恢复：main (215,193,1036,1240)、float (1265,10,515,440)、body (1265,458,662,312，studio 宽+4)、controls (1265,778,450,658)；无重叠；bottom1436≤1440。
- 截图 3 张：`k3ii-v28-prefs-restored-main-daylight.png`（`BD2FF4E2…4027`）、`k3ii-v28-prefs-restored-body-studio.png`（`1C461C82…8BB52`）、`k3ii-v28-prefs-restored-controls.png`（`B3359FFF…29677`）。

## 3. 验证

| 项 | 结果 | 证据 |
|---|---|---|
| collect / 源 def | **603** / **589**（v27 596/582 +7） | 本轮实测 |
| focused | **113 passed**（realscreen31 + panel_hostsync3 + hostparams10 + hostdials10 + window_layout9 + panels11 + keybindings5 + controls_widgets4 + controls_panel2 + matrix_keys10 + keylabels5 + ui_theme3 + ui_theme_app3 + ui_prefs4 + ui_prefs_app3） | 本轮实测 |
| 无字体 focused | **108 passed, 5 skipped** | 本轮实测 |
| 新增测试 | `test_ui_ui_prefs.py` 4；`test_ui_ui_prefs_app.py` 3 | 报告 §3 |
| 隐藏 Tk smoke | `v28_prefs_smoke.py` 通过 | `_analysis/refs/`（ignored） |
| 真窗 CUA | prefs 恢复四窗（daylight+studio）无重叠；3 张截图 | CUA `getWindows/getScreenshot` |
| 全量 gate（603） | **603 passed, 0 skipped, 1 warning in 410.33 s**（pytest 411.2 / verify_all 22.6 / verify_lv 12.3 / consistency 1.0）；四项 **447.0 s**；**AV 148**；wrapper **exit 0**（04:37:17–04:44:44 本机） | `_analysis/m94_gate_full_603.txt` |
| verify_evening | **exit 0 / 全部通过**（9 段 16 项 OK；最终 04:47:59 本机） | `_analysis/m94_verify_evening.txt` |
| selfcheck / demo | `--selfcheck` **exit 0、自检结果全部通过**（4 源 OK）；`run_demo.py --fast` **exit 0** | `_analysis/m94_selfcheck.txt`、`m94_demo_fast.txt` |
| 文档门禁 | doc audit 162/162/0；consistency 全部一致（最终复跑 06:1x） | 本轮实测 |
| clean-clone | HEAD `edc6b50`：**zip 8,516,750 B；初始 3966 = tracked 3964 + 2**（运行后 clone 内另 141 生成产物）；collect **603**（1.88 s）；selfcheck 全部通过（exit 0，3.4 s）；focused **113 passed**（exit 0，6.7 s）；`--fast` **36.6 s** 四项 OK（pytest SKIP，36.4 s）；demo `--fast` exit 0；副本 `F:\gfx100s-emulator\_audit_cleanclone_v28_final` | `_analysis/m94_clean_clone_v28_final.md` |

## 4. 诚实边界 / 未做

1. **仅宿主 UI 偏好**：ui_theme、body_theme、三面板 open、float Pin/scale；**不保存**固件/镜像/检查点/宿主参数（快门/ISO/模式等）、当前页面、屏幕内容、手动窗口坐标、body 窗面（后续版本再做）。
2. 偏好文件内 ui_theme/body_theme 优先于 CLI `--ui-theme/--theme`；无 `--prefs-file` 完全不读写、不自动创建默认文件。
3. 保存触发为状态变化与主窗 close()；进程被强杀或仅系统标题栏手动拖动（不持久化）不会保存；启动恢复不重复写；隐藏 smoke 用状态动作保存验证，未在 smoke 走完整 close（既有 exit 守卫单测覆盖 close）；真实窗口关闭由用户操作触发保存。
4. float 2× 恢复在收到/抓帧后画布变 960×640（隐藏 smoke 已送帧验证；真实 auto capture 自动送帧）；初始恢复期间 350ms 后重排 + Configure 防抖。
5. 本地明文 JSON（用户显式路径）；坏文件保留不被覆盖直到下一次状态变化；多实例同文件无跨进程锁（最后写者胜）；无加密/权限特化。
6. 未改引擎/镜像/检查点；无图像后处理/光学/音频/六面/语言；未跑 soak。

## 5. 文件地图

- 代码：`k3ii/ui/ui_prefs.py`（新）、`k3ii/ui/app.py`、`k3ii/ui/panels.py`、`run_ui.py`；测试：`tests/test_ui_ui_prefs.py`（新）、`tests/test_ui_ui_prefs_app.py`（新）。
- 报告/截图：`_analysis/m94_m95_v28_ui_prefs.md`；`docs/images/k3ii-v28-prefs-restored-*.png`（3 张）；日志 `m94_*`。
- 文档：本文件、`docs/PENTAX-K3II-当前入口-v28.0-2026-12-19.md`、推进记录/计划 §9、README/审计。
