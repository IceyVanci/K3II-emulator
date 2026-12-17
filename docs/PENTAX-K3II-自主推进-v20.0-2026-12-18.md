# PENTAX K-3 II · 自主推进 v20.0（2026-12-18）

> 计划：[自主长程计划 v20.0](PENTAX-K3II-自主长程计划-v20.0-2026-12-18.md) · 审计链：[审计文档](PENTAX-K3II-审计文档-2026-12-17.md) → [独立审计报告](PENTAX-K3II-独立审计报告-2026-12-18.md) → [对照复核](PENTAX-K3II-独立审计报告-对照复核-2026-12-18.md)。
> T0 = **2026-12-18 03:14:10** 本机（goal round 1；目标持续到 **07:30**）；时间全部 `Get-Date` 实测。

## 时间线

| 时刻（本机） | 事件 | 证据 |
|---|---|---|
| 03:14:10 | T0 复核：HEAD daa03d1，clean，python 0 | git 状态 |
| 03:14–03:15 | 530 tests collected（0.50 s）；`--fast` **50.8 s** exit 0：verify_all 32.2 / verify_lv 16.8 / consistency 1.9（pytest SKIP） | T0 gate |
| 03:15–03:17 | **m65** 修 M1 + 2 条回归测试（530→532）；聚焦 27 passed（2.33 s）；fast 41.4 s exit 0（25.7/14.3/1.4） | `_analysis/m65_m1_caption_fix.md`、`_analysis/m65_fast_gate.txt` |
| 03:17–03:19 | 测试数同步 README + 当前入口（530→532）；consistency 全部一致；doc audit 162/162/0；提交 m65 | 见下 |
| 03:19–03:24 | **m66** 审计文档更正（头部 12-18 block + 逐项涉及 §0/§1/§2/§5/§6/§7/§8/§9/§10）+ 旧文案清理；27 passed；doc audit 162/162/0；consistency 一致 | `_analysis/m66_audit_corrections.md` |
| 03:24–03:26 | **m67** 验证/门禁硬化（skip 真断言 7 passed、0 skipped；无字体 27 passed；AV 计数；AST import） | `_analysis/m67_evidence_hardening.md` |
| 03:25–03:33 | **m67 全量 gate**：**532 passed, 0 skipped, 1 warning in 453.73 s**；四项 491.6 s；**AV 148 行**；exit 0 | `_analysis/m67_gate_full_532.txt` |
| 03:34–03:39 | **m68** Playback 实点：CUA 观察/截图；CUA 默认 click 无效、systemInput 审批超时；Win32 守卫点击 **32/32 guard=OK、0 SKIP**、11 键全覆盖；M1 取消路径实点 page=pb_detail_movie；截图 `06ad0df0fe24` | `_analysis/m68_playback_clicks.md`、`m68_click_log.md`、`docs/images/k3ii-realscreen-m68-m1-cancel.png` |

## 已做（按计划 A1–A4）

- **A1 / m65**：修 `k3ii/ui/realscreen.py` 的 M1（KEY8F 取消按 `_pb_detail_kind` 选 caption）+ `_pb_detail_kind` 残留清理；新增 `test_detailed_movie_overlay_cancel_restores_movie_caption`、`test_playback_caption_matches_state_for_all_reachable_states`。
- 复测修复后序列：page=pb_detail, kind=movie, fields_drawn=28, caption==CAPTION_PB_DETAIL_MOVIE；BFS 3720 状态 0 mismatch（修复前 5460 状态 60 mismatch）。
- **A2 / m66**：审计文档头部加 12-18 更正块 + 逐项改（30→26；skip 行为条件；clean-clone commit；+21；C14/C19 部分成立；C20/C21 范围；R1 AV；R7 字体；D9 撤回；证据范围）；清 run_ui/run_demo/realscreen 旧文案；README/入口 no-CPU claim 限定 + skip wording。见 `_analysis/m66_audit_corrections.md`。
- **A3 / m67**：`tests/test_host_fwstate.py` 的 skip 改真断言（S1→byte5.bit4；7 passed）→ 全量 0 skipped；`test_ui_realscreen.py` 字体断言只在真 Windows 字体路径下；`check_all.py` 成功时打印 AV 计数；`test_realscreen_does_not_touch_machine` 改 AST import 检查。`--fast` 41.9 s；见 `_analysis/m67_evidence_hardening.md`。
- **A4 / m68**：CUA 观察窗口；CUA 默认 click 对 Tk 无效、systemInput 审批超时（未发输入）；改用 m51 风格 Win32 守卫点击（`_analysis/m68_playback_click_probe.py`，11 键中心由 640×132 网格重算、16 个画面 sha 对照）：32/32 guard=OK，0 SKIP；覆盖全部 11 键；CUA 截图证明 M1 取消后 caption 为 Movies。见 `_analysis/m68_playback_clicks.md`。
- 下一步：A5 soak e63 → A6 复核收口。
