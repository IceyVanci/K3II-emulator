# PENTAX K-3 II 固件模拟器 · 收口 v34.0（2026-12-19 下午 · realscreen MENU 按键修复：宿主演示菜单 P1）

> 触发：用户反馈「menu 按键仍然无法正常工作」→ 分析/设计 → 用户 13:56「按照方案进行持续自主推进」。基线 v33.0 `3d26ef1`/`f8b8a3c`（620 tests）；本轮 **631 tests**。
> 入口 [v34.0](PENTAX-K3II-当前入口-v34.0-2026-12-19.md)；报告 `_analysis/m102_v34_menu.md`；记录 [推进 v24.0](PENTAX-K3II-自主推进-v24.0-2026-12-19.md)/计划。

## 0. 一句话

修复 realscreen 的 MENU 无动作：新增宿主演示菜单（手册 印刷 p.19/PDF p.21 顶部 6 项 + Image Capture Settings 4 项，P1）；MENU 进入/退出，4WU/4WD 上下、4WOK 进入/确认、4WL/4WR 子菜单改 3 个 HostParams；键条 11→13（7+6）；Playback 与完整页签/菜单表留 P2。测试 620→**631**（+11）；隐藏 Tk 点击路径 + 可见 Tk 截图。

## 1. 交付

- 新 `k3ii/ui/hostmenu.py`：ROOT_ITEMS（6）/SUBMENU_ITEMS（4），HostMenuModel（move/enter/back/adjust），root_values/submenu_values；全 ASCII 画面字符串。
- `k3ii/ui/realscreen.py`：CAPTION_MENU、render_menu（480×320、root/submenu、选中反显、ICONS/tabs/软键/提示/双行脚注）；RealStatusSource 菜单状态/`_handle_menu_key`/info/help/legend；exit 还原 panel 变体 caption；Playback 不接。
- `keylabels.py`：REALSCREEN_KEY_ORDER 13 键（+4WU/4WD）；`app.py`：13 键 7 列布局、`_on_direct_without_fold` 按 handler 结果给准确状态；`run_ui.py` 文案。
- 测试：新 `test_ui_hostmenu.py` 5、`test_ui_realscreen_menu.py` 6；更新 realscreen/matrix/hostparams；全过。

## 2. 证据

- 隐藏 Tk 点击 smoke：rect 13 两行 y6/y69；点击 MENU→menu、4WD→root=1、4WOK→image_capture、4WD+4WR→14M、4WL→24M、4WOK→root confirmed、MENU→status；详见报告 §3。
- 可见 Tk 绑定补充（mapped 窗口 3s，Tk `event_generate('<Button-1>')` 非系统鼠标）：MENU→menu→4WD/4WOK(image_capture)→4WD/4WR(14M,notice)→4WOK/KEY90→status，HostParams 保留 14M；`v34_menu_event_visible.py`。
- 可见 Tk/CUA 截图 3 张（sha 以 `Get-FileHash` 为准）：`k3ii-v34-realscreen-13keys-status.png`（`AC9EEC97…B97D8`）、`k3ii-v34-menu-root.png`（`6178AB5C…D99B`）、`k3ii-v34-menu-submenu.png`（`B2D0B486…0B18F`）。
- 4 窗 bounds：main(33,26,1036,1308)、float(1083,10,515,440)、body(1083,458,790,312)、controls(1083,778,587,658) 无叠。

## 3. 验证

| 项 | 结果 | 证据 |
|---|---|---|
| collect / 源 def | **631** / **617**（620/606 +11） | 本轮实测 |
| focused | **141 passed** | 本轮实测 |
| 无字体 focused | **136 passed, 5 skipped** | 本轮实测（以门禁为准） |
| 新测试 | `test_ui_hostmenu.py` 5；`test_ui_realscreen_menu.py` 6；更新 3 个既有 UI 测试文件 | 报告 §4 |
| 隐藏 Tk 点击 | `_analysis/refs/v34_menu_click_smoke.py` 通过 | 报告 §3 |
| 真窗截图 | 3 张（13 键状态 / 菜单根页 / 子菜单 14M）；无叠 | CUA |
| 全量 gate（631） | **631 passed, 0 skipped, 1 warning in 387.51 s**（pytest 388.4 / verify_all 22.6 / verify_lv 11.3 / consistency 0.8）；四项 **423.1 s**；**AV 148**；wrapper **exit 0**（14:13:32–14:20:35 本机） | `_analysis/m103_gate_full_631.txt` |
| verify_evening | **exit 0 / 全部通过**（9 段 16 项 OK；最终 14:23:39 本机） | `_analysis/m103_verify_evening.txt` |
| selfcheck / demo | `--selfcheck` **exit 0、自检结果全部通过**（4 源 OK，14:23:42）；`run_demo.py --fast` **exit 0**（14:23:53） | `_analysis/m103_selfcheck.txt`、`m103_demo_fast.txt` |
| 文档门禁 | **doc audit 162 处命中 / 已解释 162 / 未解释 0；consistency 全部一致**（14:49 复跑，exit 0） | 本轮实测 |
| reviewer-v30 v34 只读复核 | **通过：无 Blocker / 无 Major；1 Minor + 2 Nit**（Minor：`run_ui --help` 旧 11 键文案；Nit：handler 异常吞/ BFS attrs 未含 `_before_menu/_menu`）→ 均已修（见下）；独立 BFS 20 万状态 / 1,424,696 转移 caption+退出还原 0 违反；`m103_review_v34.md` | 复核 |
| clean-clone | HEAD `1ae1ef8`：**zip 9,754,523 B；初始 4018 = tracked 4016 + 2**；collect **631**（1.79 s）；selfcheck 全部通过（exit 0，3.2 s）；focused **141 passed**（6.9 s）；`--fast` **33.9 s** 四项 OK（33.8 s；verify_all 21.7/verify_lv 11.2/consistency 0.9）；demo exit 0（11.4 s）；副本 `F:\gfx100s-emulator\_audit_cleanclone_v34_final` | `_analysis/m103_clean_clone_v34_final.md` |

### v34.0 reviewer 收尾修订（已填数）

- Minor 修：`run_ui.py` docstring + `--realscreen` argparse help → 13 键 7+6 / MENU 宿主菜单描述（`--help` 不再说 11 键）；
- Nit 修：`_on_direct_without_fold` handler 异常显示『宿主界面动作异常（…）』（不再只显本页无动作）；`test_ui_realscreen.py` BFS attrs 加 `_before_menu` + 菜单 layer/index（非 menu 页折叠 None；notice 仍由专门测试覆盖）；
- 可见 Tk 绑定 smoke：`v34_menu_event_visible.py`（mapped 窗口 3s，`event_generate('<Button-1>')`，非系统鼠标）通过 `MENU→menu→4WD/4WOK→4WD/4WR 14M→4WOK/KEY90→status 14M`；
- 复核后最终 gate（HEAD 043bf18，14:36:17–14:42:56）：**631 passed, 0 skipped, 1 warning in 366.50 s**（pytest 367.3 / verify_all 20.1 / verify_lv 10.7 / consistency 0.8）；四项 **398.9 s**；AV 148；wrapper exit 0 elapsed 399.1s → `_analysis/m103_gate_final_631.txt`。复核后 verify_evening（14:46:01，exit0）、selfcheck（14:46:04，exit0）、demo（14:46:18，exit0）→ `m103_*_final.txt`。reviewer-v30 收尾复核通过（无遗留）。final clean-clone（HEAD 135ee36，14:47:55–14:49:12）：zip **9,764,574 B**；tracked **4018**；初始 **4020=tracked4018+2**；collect **631**（1.85 s，exit0 2.4 s）；selfcheck OK（3.0 s）；focused **141 passed**（17.0 s）；`--fast` **39.8 s**（39.7 s；verify_all 25.7 / verify_lv 13.2 / consistency 0.8）；demo exit0（14.0 s）→ `_analysis/m103_clean_clone_v34_final2.md`。

## 4. 诚实边界 / 未做

1. 宿主演示菜单：p.19/p.21 顶部画面近似（6+4 示例），**不是完整菜单表（p.22–28 未录）/不是真机菜单树/不是固件像素**；菜单动作是宿主演示推断。
2. P1 仅页签 1 + Image Capture Settings 子菜单（3 HostParams + PEF 示例）；其它 5 行只展示+提示；4WL/4WR root 不切页签；Playback MENU 不接；`--fwmenu/--camera` 固件字库菜单口径不变。
3. 只改 HostParams 宿主参数（changed-only 既有联动）；不写固件/镜像/检查点/引擎；不写图像后处理。
4. 键条 13 键使图例变长、主窗 1240→1308；2560×1440 内四窗无叠，小屏兜底未穷举。CUA 系统输入点击超时未计入证据；点击路径由隐藏 Tk `_on_key_click` 实测；真实鼠标请用户手点。

## 5. 文件

- 代码：`k3ii/ui/hostmenu.py`（新）、`k3ii/ui/realscreen.py`、`k3ii/ui/app.py`、`k3ii/ui/keylabels.py`、`run_ui.py`。
- 测试：`tests/test_ui_hostmenu.py`（新）、`tests/test_ui_realscreen_menu.py`（新）、`tests/test_ui_realscreen.py`、`tests/test_ui_matrix_keys.py`、`tests/test_ui_hostparams.py`。
- 图：`docs/images/k3ii-v34-*.png`（3 张）；报告 `_analysis/m102_v34_menu.md`；日志 `m103_*`。

---

## v34.1 用户实测反馈修复（2026-12-19 15:xx 追加；v34.0 收口后 hotfix）

- 用户回报：① 窗口宽度自动不断变化；② 进 menu 后卡死。
- 根因 ①：Tk 根窗无显式 geometry，status/caption/help 文案 reqwidth 变化 → 主窗 794↔1036 抖动，auto_arrange 面板跟着跳（进入菜单 caption req 981 → 1001）。修：`TkApp(main_size=(1034,1293))` + run_ui realscreen 接线；CUA 外框 1036×1325，24×0.2s 轮询同 bounds；其它模式 main_size=None 不变。
- 根因 ②：`--auto` 的 `session.run(100000)` 撞 `UC_ERR_INSN_INVALID` 后 `_run_worker` 逐条重试补 target（每轮 +1 条即错）卡住 UI worker；4WD/4WR/4WOK 的 tap_matrix 排队 → 菜单死（KEY90 主线程仍可退层）。修：`_run_worker` 遇 `error/stop_reason=uc-error` 立即 break、`last_run_error`；`_auto_step` 遇错停自动刷新并状态栏提示。快速复测：4WD→4WR 14M→4WOK→MENU→status 14M；无点击 auto run 5.91→5.92。
- 测试：collect **633** / 源 def **619**（+2 `test_ui_session.py`）；19 UI focused **141 passed**；+session **158 passed**；无字体 **153 passed, 5 skipped**；改 1 断言（run_ui main_size）。报告 `_analysis/m104_v34_1_width_freeze.md`、[修复 v34.1](PENTAX-K3II-修复-v34.1-2026-12-19.md)。
- 全量 gate（633）：**633 passed, 0 skipped, 1 warning in 361.16 s**（pytest 361.9 / verify_all 19.9 / verify_lv 10.8 / consistency 0.8）；四项 **393.4 s**；**AV 148**；wrapper **exit 0** elapsed 393.5s（15:27:08–15:33:41 本机）→ `_analysis/m104_gate_full_633.txt`；verify/selfcheck/demo：verify_evening **exit 0 / 全部通过**（9 段 16 项 OK，15:36:33）；selfcheck **exit 0 / 全部通过**（15:36:36）；run_demo --fast **exit 0**（15:36:47）→ `m104_verify_evening.txt` / `m104_selfcheck.txt` / `m104_demo_fast.txt`；clean-clone：HEAD `4cde4bd`（v34.1）：zip **9,776,880 B**；tracked **4021**；初始 **4023=tracked4021+2**；collect **633**（1.80 s，exit0 2.3 s）；selfcheck OK（3.0 s）；focused **141 passed**（13.4 s）；`--fast` **31.1 s**（31.0 s；verify_all 19.6 / verify_lv 10.6 / consistency 0.8）；demo exit0（11.1 s）；clone `F:\gfx100s-emulator\_audit_cleanclone_v341_final` → `m104_clean_clone_v341_final.txt`。边界：不改引擎/固件/镜像/检查点；uc-error 的 invalid PC 根因未查，auto 停+提示、宿主菜单/按键仍可操作；仅 realscreen 固定初始尺寸。

## v34.2 uc-error 根因修复（2026-12-19 23:xx 追加）

- 追根因（m105）：`KeyPad._invoke` 直调采样只还原 PC/SP/CPSR/timer，未还原 R0–R12/LR；`--auto` 3×100k（ins=1140500000）后 `bridge.tap_matrix` 采样，下一次 auto run 从坏现场继续 → PC=0x40A01804、`UC_ERR_INSN_INVALID`（R0/R1/R2/LR 被改；2/4 runs 后同 tap 不触发）。
- 修：`_CALL_SAVE_REGS=(R0..R12,LR)`；`saved_regs` 开头保存、finally 全还原（旧 timer/max_ins/CPSR/SP/PC 逻辑保持）。修后 3run→4WD→4WOK→run=1140600156 max-instructions/last None；继续 10 次 run 1140800000→1141700000 全正常。
- 回归：`test_sample_restores_continuation_registers_after_auto_runs`（17 regs before==after；next run OK）；collect **634**（633+1）/源 def **620**；19 UI focused **142 passed**；+session **159 passed**；无字体 **154 passed,5 skipped**。
- reviewer-v30 v34.2 **通过（无 Blocker/Major）**；1 既有 Minor（探针清 pending IRQ/WFI/CPSR/stop_reason 未还原）已同轮修：`saved_sched` 六字段保存/还原，实测 `_pending_irq=29/_due_irq=29` 前后一致；1 文档 Nit 已改；`m105_review_v34_2.md`。
- 全量 gate（634）：**634 passed, 0 skipped, 1 warning in 397.38 s**（pytest 398.0 / verify_all 22.1 / verify_lv 11.6 / consistency 0.7）；四项 **432.4 s**；**AV 149**；wrapper **exit 0** elapsed 432.5s（23:39:22–23:45:55 本机）→ `_analysis/m105_gate_final_634.txt`；此前 v34.2 首轮 gate（GPR 修复后）634 passed/389.96s/四项423.8s/AV149 exit0（`m105_gate_full_634.txt`）；verify/selfcheck/demo：verify_evening **exit 0 / 全部通过**（9 段 16 项 OK，23:49:16）；selfcheck **exit 0 / 全部通过**（23:49:19）；run_demo --fast **exit 0**（23:49:32）→ `m105_verify_evening.txt` / `m105_selfcheck.txt` / `m105_demo_fast.txt`；clean-clone：HEAD `0cfc7f9`（v34.2）：zip **9,790,812 B**；tracked **4025**；初始 **4027=tracked4025+2**；collect **634**（1.64 s，exit0 2.1 s）；selfcheck OK（3.1 s）；focused **142 passed**（16.0 s）；`--fast` **33.4 s**（33.3 s；verify_all 21.3 / verify_lv 11.3 / consistency 0.7）；demo exit0（12.0 s）；clone `F:\gfx100s-emulator\_audit_cleanclone_v342_final` → `m105_clean_clone_v342_final.txt`。边界：只改宿主 keypad 探针寄存器/状态还原，不改 engine/Cpu/固件/镜像/检查点；v34.1 兜底保留。
