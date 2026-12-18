# PENTAX K-3 II 固件模拟器 · 收口 v30.0（2026-12-19 凌晨场 · GFX 对标窗口显示：自动整理开关 + 全部开/关）

> **v32 更正**：`--no-auto-arrange` 的优先级已改为**显式 flag 优先于 prefs**（`TkApp(auto_arrange=None)`；未给 flag 才用 prefs；见 [收口 v32.0](PENTAX-K3II-收口-v32.0-2026-12-19.md)）。下文 v30 当时写的『prefs 覆盖 CLI』说法作废；其余 v30 行为不变。
>
> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；持续到 11:30、不早停）。goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`（rev3；objective=v23 收口 + v24+ 窗口显示至 11:30）。
> 计划 [自主长程计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)；记录 [自主推进 v24.0](PENTAX-K3II-自主推进-v24.0-2026-12-19.md)；入口 [v30.0](PENTAX-K3II-当前入口-v30.0-2026-12-19.md)；报告 `_analysis/m97_v30_window_actions.md`；上一段 [收口 v29.0](PENTAX-K3II-收口-v29.0-2026-12-19.md)（`40f70bd`；607 tests）。

## 0. 一句话

窗口管理再补：**自动整理开关** `auto_arrange`（默认开；关后主窗移动/缩放/开面板不自动重排，手动整理/F10 仍可用；控制窗按钮/CLI `--no-auto-arrange`/prefs 持久化）与 **全部开/关**（`close_all_panels`/`open_all_panels`；控制窗 `收起全部面板`↔`打开全部面板` 动态文案；状态栏反馈）。控制窗 498×658 两行新按钮无截断；v30 四窗 origin CUA 无重叠（main 1036×1240、float 515×440、body 790×312、controls 498×658）。测试 607→**611**（+4）。

## 1. 交付

- `ui_prefs.py`：默认/sanitize/snapshot 增 `auto_arrange`（严格 bool，非法回退 True+warning；旧 prefs 缺省 True）。
- `app.py`：`auto_arrange` 参数/初始值；`_on_root_configure` 门控；`open_panel` 的 arrange+after350 门控；`toggle_auto_arrange()`（翻转/保存/刷新控制窗/状态）；`open_all_panels()`（未开者 show；auto 开则统一排一次；状态）；`close_all_panels()`（全 hide；状态）；open/close changed 后 `_refresh_controls_panel`。
- `controls_panel.py`：`auto_btn`（qrow1）`自动整理：开/关（点此切换）`；`all_btn`（qrow2）`收起全部面板`↔`打开全部面板`；`_on_auto_arrange`/`_act_toggle_all`；无能力安全 False+状态；destroy 清引用。
- `run_ui.py`：`--no-auto-arrange`；TkApp `auto_arrange=not getattr(args,"no_auto_arrange",False)`；docstring/help/prefs help；prefs 文件 auto_arrange 优先。

## 2. 证据

- 隐藏 smoke `_analysis/refs/v30_window_actions_smoke.py`：初始 auto True/按钮文案；invoke auto_btn→False、prefs False、状态说明、`_on_root_configure` 不设 `_arrange_job`；再→True、配置可调度；all_btn 收→open_ids=()、三 visible False、按钮『打开全部面板』、prefs open 全 False、状态『已收起全部宿主面板（3 个…）』；再→全开、按钮『收起全部面板』、prefs 全 True、状态『已打开全部宿主窗口（+3；自动整理）』。
- 真实 CUA v30（origin 四窗）：main(33,26,1036,1240)、float(1083,10,515,440)、body(1083,458,790,312)、controls(1083,778,498,658) → 无叠；controls 截图 498×658 `docs/images/k3ii-v30-controls-window-origin.png`（`4ED200C268FC068FA9185BC65BB71741E7421F75C667043FB0EB0D5247A677CC`）。

## 3. 验证

| 项 | 结果 | 证据 |
|---|---|---|
| collect / 源 def | **611** / **597**（v29 607/593 +4） | 本轮实测 |
| focused | **121 passed**（各 UI 文件合计；见报告/推进） | 本轮实测 |
| 无字体 focused | **116 passed, 5 skipped** | 本轮实测 |
| 新增/更新测试 | `test_ui_window_actions.py` 3（新）；`test_ui_controls_panel.py` 3（+1）；`test_ui_ui_prefs.py` 4；`test_ui_ui_prefs_app.py` 4 | 报告 §3 |
| 隐藏 Tk smoke | `v30_window_actions_smoke.py` 通过 | `_analysis/refs/`（ignored） |
| 真窗 CUA | 四窗无叠；controls 498×658 新按钮完整；截图 1 张 | CUA `getWindows/getScreenshot` |
| 全量 gate（611） | **611 passed, 0 skipped, 1 warning in 412.06 s**（pytest 412.9 / verify_all 22.8 / verify_lv 12.2 / consistency 1.1）；四项 **449.0 s**；**AV 148**；wrapper **exit 0**（05:10:08–05:17:37 本机） | `_analysis/m97_gate_full_611.txt` |
| verify_evening | **exit 0 / 全部通过**（9 段 16 项 OK；最终 05:20:16 本机） | `_analysis/m97_verify_evening.txt` |
| selfcheck / demo | `--selfcheck` **exit 0、自检结果全部通过**（4 源 OK）；`run_demo.py --fast` **exit 0** | `_analysis/m97_selfcheck.txt`、`m97_demo_fast.txt` |
| 文档门禁 | doc audit 162/162/0；consistency 全部一致（最终复跑 06:1x） | 本轮实测 |
| clean-clone | HEAD `c713583`：**zip 8,668,958 B；初始 3982 = tracked 3980 + 2**；collect **611**（1.64 s）；selfcheck 全部通过（exit 0，3.0 s）；focused **121 passed**（exit 0，5.7 s）；`--fast` **31.8 s** 四项 OK（pytest SKIP，31.7 s）；demo `--fast` exit 0；副本 `F:\gfx100s-emulator\_audit_cleanclone_v30_final` | `_analysis/m97_clean_clone_v30_final.md` |

## 4. 诚实边界 / 未做

1. `auto_arrange` 只控制自动排布：关后主窗移动/缩放、开新面板不自动排；新面板可能按 Tk 默认位置出现直到手动整理；手动 `整理窗口`/F10 永远有效。
2. `--no-auto-arrange` 在提供 `--prefs-file` 且 prefs 有 auto_arrange 时由 prefs 覆盖（与 ui_theme/body_theme 相同规则）；无 prefs 时 CLI 生效；旧 prefs 缺省→True。
3. 全部开/关：close 只 hide（不销毁）；open_all 只开三宿主面板；不改主窗/屏幕/参数/主题；auto 关时 all_btn 打开后不自动排（状态提示可点整理窗口）。
4. 控制窗 450→498 宽（新增两按钮/3 行 hint，高 658）；四窗/小屏边界沿用现有自适应，未穷举；无持久化面板坐标。
5. 未改引擎/镜像/检查点；无图像后处理/光学/音频/六面；未跑 soak。

## 5. 文件地图

- 代码：`k3ii/ui/app.py`、`k3ii/ui/controls_panel.py`、`k3ii/ui/ui_prefs.py`、`run_ui.py`；测试：`tests/test_ui_window_actions.py`（新）、`tests/test_ui_controls_panel.py`、`tests/test_ui_ui_prefs.py`、`tests/test_ui_ui_prefs_app.py`。
- 报告/截图：`_analysis/m97_v30_window_actions.md`；`docs/images/k3ii-v30-controls-window-origin.png`；日志 `m97_*`。
- 文档：本文件、`docs/PENTAX-K3II-当前入口-v30.0-2026-12-19.md`、推进记录/计划 §9、README/审计。
