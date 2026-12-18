# PENTAX K-3 II 固件模拟器 · 收口 v32.0（2026-12-19 清晨场 · GFX 对标窗口显示：记住窗口位置 + reviewer-v30 复核修复）

> 触发：用户 2026-12-19 02:23 指令（对标 GFX 的窗口显示功能；不做图像后处理等复杂流程；持续到 11:30、不早停）。goal `goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`（rev3）。
> 计划 [自主长程计划 v24.0](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)；记录 [自主推进 v24.0](PENTAX-K3II-自主推进-v24.0-2026-12-19.md)；入口 [v32.0](PENTAX-K3II-当前入口-v32.0-2026-12-19.md)；报告 `_analysis/m99_v32_positions_reviewfix.md`；复核 `_analysis/m97_review_v30.md`；上一段 [收口 v31.0](PENTAX-K3II-收口-v31.0-2026-12-19.md)（`88d117b`；613 tests）。

> 收口后 reviewer-v30 addendum（`_analysis/m99_review_v32_addendum.md`，只读）：**无 Blocker/Major**；确认 1 Major+4 Minor 全修；新发现 2 Minor（无 `--prefs-file` 时『记住窗口位置』文案仍称写入偏好；记住时整表替换丢不可见旧位置）+ Nit → **在 v33.0 修复**。

## 0. 一句话

v32.0：**记住窗口位置**（控制窗 `记住窗口位置` 按钮 → prefs `positions`；自动整理关时重启/重开按 geometry 坐标恢复；控制窗 587×658）；同时修完 reviewer-v30 的 **1 Major + 4 Minor**：init after350 auto 门控/`_debounced_arrange`/`_delayed_arrange`/Float/Body arrange 门控；`--no-auto-arrange` 显式优先 prefs；机身窗关闭 F11 走存储路径（不再隐藏 panel.cycle_face）；`open_panel show` 失败回滚不留脏状态。测试 613→**619**（+6）；隐藏 smoke + 真实 CUA positions 演示/截图。

## 1. 交付

- `ui_prefs.py`：`positions` 默认 `{}`；sanitize（dict；float/body/controls；`[x,y]` 非 bool 整数 ±100000；非法逐项忽略+warning；非对象 warning）；snapshot。
- `app.py`：`_window_positions` 加载；snapshot `positions`；`remember_window_positions()`（读 `top.geometry()` 的 `+x+y`，fallback winfo_rootx/y；写/保存/状态；无可见不改旧值）；`open_panel` auto 关时 `panel.move(*saved)`；`_delayed_arrange` helper + init/open after350 改用它；`_debounced_arrange` auto 门控；`_cycle_body_face` 改按 `window_layout.is_open('body')` 判定并同步隐藏 panel.face；`open_panel` show 异常回滚；`auto_arrange=None` 默认语义（None→prefs/True；显式 bool 优先）。
- `panels.py`：`FloatMonitorPanel._on_scale` 仅 auto true 时 arrange；`BodyPanel.set_face` 仅 auto true 且 visible 时 arrange。
- `controls_panel.py`：`pos_btn`（`记住窗口位置` qrow2）；`_act_remember_positions`；qrow2 五按钮（宽 587×658 无截断）。
- `run_ui.py`：`auto_arrange=(False if args.no_auto_arrange else None)`；help/docstring 更新『显式 flag 优先 prefs』。

## 2. 证据

- 隐藏 smoke `_analysis/refs/v32_positions_smoke.py`：auto=false + positions 启动→三 panel `_pos` = saved；0.9s 后 arrange_calls 0、job None；remember 返回 saved 原值；body 关→F11→front/panel.face front/status→open body face front pos saved；显式 auto=True vs prefs false→True；None→False。
- 真实 CUA positions 演示（prefs auto=false；float[1550,10]/body[1550,458]/controls[1550,778]）：8s 后 main(33,26,1036,1240)、float(1557,10,515,440)、body(1557,458,790,312)、controls(1557,778,587,658)（x=geometry+7px 外框；无自动重排）；截图 `docs/images/k3ii-v32-controls-remember-positions.png` 587×658 `05A7C39678BB2E9DCB281E5BE5575E8E9AC79891E61CE69C64346458E1744DCB`（qrow2 五按钮含 记住窗口位置 完整）。
- 复核修复逐项见 `m99_v32_positions_reviewfix.md` §2（含回归测试名）。

## 3. 验证

| 项 | 结果 | 证据 |
|---|---|---|
| collect / 源 def | **619** / **605**（v31 613/599 +6） | 本轮实测 |
| focused | **129 passed** | 本轮实测 |
| 无字体 focused | **124 passed, 5 skipped** | 本轮实测 |
| 新增测试 | window_actions +4；prefs_app +1；controls_panel +1；prefs positions 断言 | 报告 §4 |
| 隐藏 Tk smoke | `v32_positions_smoke.py` 通过 | `_analysis/refs/` |
| 真窗 CUA | positions prefs 恢复 bounds 正确 + 控制窗 587×658 截图 | CUA |
| 全量 gate（619） | **619 passed, 0 skipped, 1 warning in 345.73 s**（pytest 346.3 / verify_all 19.5 / verify_lv 10.4 / consistency 0.7）；四项 **377.0 s**；**AV 148**；wrapper **exit 0**（05:38:36–05:44:53 本机） | `_analysis/m99_gate_full_619.txt` |
| verify_evening | **exit 0 / 全部通过**（9 段 16 项 OK；最终 05:47:52 本机） | `_analysis/m99_verify_evening.txt` |
| selfcheck / demo | `--selfcheck` **exit 0、自检结果全部通过**（4 源 OK）；`run_demo.py --fast` **exit 0** | `_analysis/m99_selfcheck.txt`、`m99_demo_fast.txt` |
| 文档门禁 | doc audit 162/162/0；consistency 全部一致（最终复跑 06:1x） | 本轮实测 |
| clean-clone | HEAD `3c80a3d`：**zip 8,815,712 B；初始 3996 = tracked 3994 + 2**；collect **619**（1.38 s）；selfcheck 全部通过（exit 0，2.9 s）；focused **129 passed**（exit 0，5.6 s）；`--fast` **30.3 s** 四项 OK（pytest SKIP，30.2 s）；demo `--fast` exit 0；副本 `F:\gfx100s-emulator\_audit_cleanclone_v32_final` | `_analysis/m99_clean_clone_v32_final.md` |

## 4. 诚实边界 / 未做

1. positions 仅在 auto_arrange=false 时恢复/应用；auto 开仍自动排（记忆值保留不生效）；按 Tk geometry 坐标恢复（本机 x 外框 +7px 观察，y 一致）；允许 ±100000 负坐标；不校验多屏/DPI 是否仍存在。
2. 位置是『记住』的：拖动后需点 `记住窗口位置` 才更新；不持续跟踪每次拖动；关闭时不自动采样；新开/重开用已记位置。
3. 控制窗 498→587 宽（新增按钮；仍 < body 790；2560 屏 fit）；演示 main(33,26) 与右列(1557) 不叠。
4. `--no-auto-arrange` 现在显式优先 prefs（v32 更正 v30 旧说法：旧 prefs 无 auto_arrange 时不再吃掉 CLI flag）；未给 flag 时 prefs 值（缺省 true）生效。
5. 无固件/镜像/检查点/引擎改动；无图像后处理；未跑 soak；多屏/DPI 未穷举。

## 5. 文件

- 代码：`k3ii/ui/app.py`、`k3ii/ui/panels.py`、`k3ii/ui/controls_panel.py`、`k3ii/ui/ui_prefs.py`、`run_ui.py`；测试：`tests/test_ui_window_actions.py`、`tests/test_ui_ui_prefs.py`、`tests/test_ui_ui_prefs_app.py`、`tests/test_ui_controls_panel.py`。
- 报告/复核/截图：`_analysis/m99_v32_positions_reviewfix.md`、`_analysis/m97_review_v30.md`、`docs/images/k3ii-v32-controls-remember-positions.png`；日志 `m99_*`。
- 文档：本文件、`docs/PENTAX-K3II-当前入口-v32.0-2026-12-19.md`、推进记录/计划 §9、README/审计。
