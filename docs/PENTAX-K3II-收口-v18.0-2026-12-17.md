# PENTAX K-3 II 固件模拟器 · 收口 v18.0（2026-12-17 凌晨场）

> 执行窗口：**2026-12-17 02:49:57 → 07:30**（T0 = 02:49:57 本机 `Get-Date`；goal round 1 于 02:48:54 到达，计划 [v18.0](PENTAX-K3II-自主长程计划-v18.0-2026-12-17.md) 02:43 已落盘）。
> 新入口：[当前入口-2026-12-17](PENTAX-K3II-当前入口-2026-12-17.md)；逐条推进记录：[自主推进-2026-12-17](PENTAX-K3II-自主推进-2026-12-17.md)。
> 所有数字为本机实测（`Get-Date` 现算时刻）；证据路径见各节。
> **收尾记录**：用户于 **2026-12-17 10:26:26**（已过 07:30；会话等待工具被中断后）叫停收尾；06:00–10:26 无代码/文档改动；10:27:37–10:28 收尾复核：`--fast` **30.7 s 四绿**、doc audit 0、selfcheck 4 源 OK、collect 518、git clean、python 0。

## 0. 一句话

v18.0 **完成 G1–G6 全部目标并超额**：沙箱垫片入库 + 全量 **518 → 517 passed, 1 skipped / 364.82 s**（m56 后最终；`check_all` 四项全通过 396.9 s @04:13:33；m55 后为 365.73 s / 398.2 s）；路线 A 从两屏扩成**四屏**（m48 数据/文案更正、m49 selection 第三态、m50 Live View 占位+26 字段 HUD+LIVE 宿主演示键），m52/m53 打磨（Control Panel 全名折行、Status 按手册 印刷 p.10 修），m56 独立审查修正（`STATUS_LIST_ONLY` 3 项/23 项口径、m51 计数 15 次点击/LIVE 4 次成功、字体回退守护、Live View 竖线右移），m51 真鼠标复点（10 遗留键 + DISP 三态 + LIVE），m54/m55 交付预览/合图/真窗口截图/README §0.5.2；测试 **500 → 518**；soak e60：**3/3 ok**（360.63/363.45/366.58 s，mean 363.55 s，518×3，source_dirty_runs []）。

---

## 1. 时间线（本机时钟）

| 时刻 | 事件 |
|---|---|
| 02:34–02:43 | 交接后新对话：用户要求「创建接下来的自主长程任务规划」→ 复核 HEAD 9fc95a6/510/clean → v18.0 计划落盘 + 入口/README 挂指针（`d37dd26` 02:43） |
| 02:48:54 | goal round 1 到达：「按方案继续推进…到 7:30 收尾」 |
| 02:49:01 | 复核：HEAD d37dd26、clean、python 0、510 collected；**T0 = 02:49:57** |
| 02:49:58–02:56:56 | 全量 510 gate（垫片入库后）：**509 passed, 1 skipped in 378.69 s**；`check_all` 四项全通过 **421.5 s**；提交 a060a00（G1） |
| 02:57–03:01:40 | 同 shim 环境 `verify_evening` **16 OK / 0 FAIL**；doc audit 162/162/0；selfcheck 4 源；demo --fast 0 |
| 03:03–03:07 | **m48** 路线 A 数据/文案更正 + golden 测试（510→512）；`--fast` 32.2 s；提交 50f370d |
| 03:08–03:10 | **m49** Shooting Info Display selection 第三态（512→513）；`--fast` 31.7 s；提交 bb61255 |
| 03:11–03:15 | **m50** Live View（拉伸项）+ LIVE 宿主演示键（513→516）；`--fast` 31.7 s；提交 de21327 |
| 03:16–03:20 | **m51** 真鼠标实点复核（--camera 10 键全过 + 4WD 复验；--realscreen DISP 三态 + LIVE；LIVE 首击异常如实记）；提交 8082b68 |
| 03:21–03:23 | **m52** Control Panel `wrap_label` 折行（516→517）；`--fast` 31.7 s；提交 08c2f91 |
| 03:24–03:26 | **m53** Status 按手册 p.10 图修 + `STATUS_LIST_ONLY`（517→518）；`--fast` 31.9 s；提交 4ca9f3c |
| 03:27–03:29 | **m54** 四屏预览/合图重生成 + README §0.5.2（提交 a84d435）；**m55** 真窗口截图（提交 56658f4） |
| 03:29:58–03:36:37 | 全量 **518** gate：**517 passed, 1 skipped in 365.73 s**；`check_all` 四项全通过 **398.2 s**（日志 `m55_gate_full_518_0330.txt`） |
| 03:37–03:39:01 | `verify_evening` **16 OK / 0 FAIL**（`m55_verify_evening_0337.txt`）；doc audit 0；selfcheck 4 源；demo --fast 0；提交 5a8564e（m55 终检报告） |
| 03:39:52–03:58:04 | **soak e60**（v18 基础版 518，HEAD 5a8564e）：3/3 **ok**，exit 0；366.58 / 363.45 / 360.63 s；tests 518×3（517 passed, 1 skipped each）；source_dirty_runs []；日志 `_analysis/soak/e60/` |
| 03:47–04:0x | **m55 独立审查**（diff-reviewer：无功能 bug；M1 口径/M2 计数/M3 入口过期 3 项必须修 + S1–S8）→ **m56 修正**（代码/测试/文档；聚焦 28 passed；--fast 31.6 s 四绿；liveview sha c17401466729；docs/images 重生成） |
| 04:06:56–04:13:33 | **m56 后全量 518 终检**：**517 passed, 1 skipped in 364.82 s**；check_all 四项全通过 **396.9 s**（日志 `m56_gate_full_518_0407.txt`） |
| 04:14–04:15:49 | `verify_evening` **16 OK / 0 FAIL**（`m56_verify_evening_0414.txt`）；doc audit 162/162/0；selfcheck 4 源 OK；demo --fast 0；collect 518；新入口 2026-12-17 / 收口 v18.0 / README 指针定稿 → 最终提交 |
| 04:18:12–04:35:45 | **soak e61**（最终代码 1fe9a75，518）：**3/3 ok**；362.58 / 343.85 / 346.43 s；tests 518×3；source_dirty_runs []（`m57_soak_e61.md`） |
| 04:37–04:38 | **clean-clone 复核（m58）**：git archive HEAD（2f89312）+ 2 ignored 资产 → 3783 文件；selfcheck OK / 13 focused passed / `--fast` 30.6 s 四绿 / demo exit 0；清理后主仓 clean（`m58_clean_clone.md`） |
| 04:38–06:00 | 收尾等待窗：只读巡检（04:48 / 04:58 / 05:12 / 05:22 / 05:31 时间点核对：HEAD/clean/python 0）；**06:00 巡检**：collect 518、consistency 一致、doc audit 0、git clean；记录提交 `f2199f7` |
| 06:00–10:26 | 会话等待（`wait_agent` 调用被中断；期间实际已过 07:30，未改任何文件）；10:26:26 用户叫停收尾 |
| 10:26–10:28 | **收尾复核**：`--fast` **30.7 s 四绿**（verify_all 19.4 s / verify_lv 10.4 s / consistency 0.9 s）、doc audit 162/162/0、selfcheck 4 源 OK、collect 518、git clean、python 0 → 收尾提交；最终汇报 |

---

## 2. 目标与完成判据（G1–G6）

| # | 目标 | 结果 | 证据 |
|---|---|---|---|
| **G1** | 门禁可复现 + 全量 510 | ✅ 垫片入库（`_analysis/sandbox_shim/sitecustomize.py`）+ `_analysis/sandbox_gate.py`；510→**509 passed, 1 skipped / 378.69 s**；`check_all` 421.5 s；verify_evening 16 OK；doc audit 0；selfcheck 4 源；demo 0 | `m48_gate_env.md`、`m48_gate_full_0249.txt`、`m48_verify_evening_0257.txt`；提交 a060a00 |
| **G2** | m48 路线 A 数据更正 | ✅ `PANEL_ITEMS`=手册 28 项原文（golden 全等）；`STATUS_ITEMS` #3/#26 补全；caption 页码双标；Control Panel 改称宿主字段索引格；删重复电池；table-verifier 独立复核 28/28、26/26、26/26、4+2 全同、页码 4/4 | `m48_routea_corrections.md`、`m48_manual_tables_verify.md`；提交 50f370d |
| **G3** | m49 第三屏 selection | ✅ `render_info_select()` 480×320；4 项原文 golden；`KEY8F` 三态循环；每态 caption/info source；仅显示不做 C/D/E | `m49_info_select_screen.md`；提交 bb61255 |
| **G4** | m50 Live View（拉伸） | ✅ 做完了：26 字段原文 golden + 示例值 HUD；**占位画面**标注；LIVE 宿主演示键（矩阵 group0 bit7/开关 0x06 固件名 LIVE；不称真机 K）；进出回原页；liveview 页 DISP 不动作 | `m50_liveview_screen.md`；提交 de21327 |
| **G5** | 实点复核 | ✅ 10 遗留键全过 + 4WD 复验（camera 15 次点击全过）；DISP 三态 + LIVE 进出回原页实点（LIVE 首击一次异常如实记；后 **4** 次成功；状态栏见采样 0x80/0x80）；探针入库 | `m51_click_evidence.md`、`m51_click_probe.py`；提交 8082b68 |
| **G6** | 收口 | ✅ 测试数同步（518）；新入口/收口/推进记录/README 指针；全量终检 + verify + doc audit + consistency；树干净；m56 审查修正闭环；07:30 终稿 | 本文件、`当前入口-2026-12-17.md`、`m55_final_gate.md`、`m56_final_gate.md`、`m55_v18_review.md`、`m56_review_fixes.md` |

**超出计划**：m52（Panel 折行）、m53（Status 按手册图修 + 覆盖清单）、m54（预览/合图/README §0.5.2）、m55（真窗口截图）、m56（独立审查修正）、soak e60 3/3。

---

## 3. 主要变更（代码/测试/文档）

### 3.1 代码

- `k3ii/ui/realscreen.py`：m48 数据/caption/删电池；m49 第三屏 + 三态；m50 `LIVEVIEW_ITEMS/EXAMPLE/CAPTION/render_liveview` + LIVE 进出；m52 `wrap_label` + `render_panel` 折行；m53 顶栏顺序/ISO 弧线/EV 标签/± 图标/卡图标；m56 `STATUS_LIST_ONLY` 3 项/23 项口径、`render_panel` 字体回退像素守护、Live View 竖线 468→474、类 docstring 四屏、select→LIVE→select 补测。
- `k3ii/host/keypad.py`：`MATRIX_KEYS` 加 `"LIVE": (0, 7)`（group0 bit7 / 开关 0x06 / CSwitchTestMode 名 LIVE）。
- `k3ii/ui/keylabels.py`：`MATRIX_LABELS` 加 LIVE；`REALSCREEN_KEY_ORDER = KEY_ORDER + ("LIVE",)`。
- `run_ui.py`：`--realscreen` help/模式/用法三/四屏口径；`--realscreen` 传 `key_order=REALSCREEN_KEY_ORDER`、`key_box=(640,132)`。
- 新增（工具/探针）：`_analysis/sandbox_shim/sitecustomize.py`、`_analysis/sandbox_gate.py`、`_analysis/m51_click_probe.py`、`_analysis/m54_refresh_realscreen_previews.py`。

### 3.2 测试（500→518）

- `tests/test_ui_realscreen.py`：5 → **13** 条（m48 +2 golden 28/26、caption 双标；m49 +1 三态/选项原文；m50 +3 字段/示例/LIVE 进出/run_ui 接线；m52 +1 wrap 不丢字；m53 +1 覆盖清单）。
- `tests/test_ui_matrix_keys.py`：10 条，更新 LIVE（MATRIX_KEYS 期望、镜像 0x06→(0,0x80)、真固件采样 LIVE bit7 → `samples == 18`、REALSCREEN_KEY_ORDER、LIVE 不进 NAV）。
- 总收集：500 → 510（m46，前一轮）→ 512 → 513 → 516 → 517 → **518**。

### 3.3 文档 / 图片

- 新增报告：`m48_gate_env.md`、`m48_routea_corrections.md`、`m49_info_select_screen.md`、`m50_liveview_screen.md`、`m51_click_evidence.md`、`m52_panel_wrap.md`、`m53_status_polish.md`、`m54_previews_and_readme.md`、`m55_screenshot.md`、`m55_final_gate.md`、`m48_manual_tables_verify.md`（table-verifier）、`m55_v18_review.md`（diff-reviewer）、`m56_review_fixes.md`、`m56_final_gate.md`。
- 文档：`docs/PENTAX-K3II-自主长程计划-v18.0-2026-12-17.md`、`docs/PENTAX-K3II-自主推进-2026-12-17.md`、`docs/PENTAX-K3II-当前入口-2026-12-17.md`（新）、`docs/PENTAX-K3II-收口-v18.0-2026-12-17.md`（本文件）；README §0.5.2 + 顶部；旧入口 12-16 与 m44/m45 报告加追记（未改旧原文）。
- 图片：`docs/images/k3ii-realscreen-status.png`（重写）、`-panel.png`（重写）、`-select.png`、`-liveview.png`、`-four.png`（984×740 合图）、`-window.png`（798×540 真窗口截图）。

---

## 4. 实测终值（本机，2026-12-17 03:36–03:39）

| 项 | 值 | 证据 |
|---|---|---|
| 全量 gate（m55 后） | pytest 366.5 s → **517 passed, 1 skipped, 1 warning in 365.73 s**；verify_all 20.1 s；verify_lv 10.7 s；consistency 0.9 s → **四项全通过 398.2 s**（03:36:37） | `_analysis/m55_gate_full_518_0330.txt` |
| **全量 gate（m56 后，最终）** | pytest 365.5 s → **517 passed, 1 skipped, 1 warning in 364.82 s**；verify_all 20.0 s；verify_lv 10.6 s；consistency 0.7 s → **四项全通过 396.9 s**（04:13:33；start 04:06:56） | `_analysis/m56_gate_full_518_0407.txt` |
| `verify_evening`（m55 后） | 16×[OK]，0 FAIL，结论全部通过（03:37:01–03:39:01） | `_analysis/m55_verify_evening_0337.txt` |
| **`verify_evening`（m56 后）** | **16×[OK]，0 FAIL；全部通过**（04:14:0x–04:15:49） | `_analysis/m56_verify_evening_0414.txt` |
| doc audit | 162 / 162 / **0 未解释** | 03:37 |
| selfcheck / demo --fast | 4 源 OK / exit 0 | 03:37 |
| 测试收集 | 518（源文件 def 504） | `pytest --collect-only` |
| 快速门禁 | `--fast` 31.9 s 四绿（m53 后）→ **31.6 s 四绿**（m56 后，04:03:5x） | 推进记录 §7b |
| 冻结基线 | 3,539,094 / 1,247 / 37 / 0 / `Root`（verify_all 绿） | gate |
| 镜像 | sha256 `1B87BF35B290E4B4E8910BEB4055C34F97504B65E249AD65E5CCC0402BD14CFC` 未变 | m48 实测 |
| 页 sha（最终） | status `cb26651370cb` / panel `1b3f115698f8` / select `88d332755a23` / liveview **`c17401466729`** | m56 后 |
| soak e60 | **3/3 ok**，exit 0；360.63 / 363.45 / 366.58 s（mean 363.55 s，median 363.45 s，total 1090.66 s）；tests [518,518,518]（各 517 passed, 1 skipped）；crashes/failures/timeouts 0；av_noise 148/run（已知 faulthandler 噪声）；source_dirty_runs []；HEAD 5a8564e | `_analysis/soak/e60/soak_result.json`、`run_0{1,2,3}.log` |
| **soak e61**（最终代码） | **3/3 ok**，exit 0；343.85 / 346.43 / 362.58 s（mean 350.95 s，total 1052.86 s）；tests [518,518,518]；source_dirty_runs []；HEAD **1fe9a75**；04:18:12–04:35:45 | `_analysis/soak/e61/soak_result.json`、`m57_soak_e61.md` |
| 收尾复核（10:27） | `sandbox_gate.py --fast` → **30.7 s 四绿**（verify_all 19.4 s、verify_lv 10.4 s、consistency 0.9 s）；doc audit 0；selfcheck 4 源 OK；collect 518；git clean；python 0 | 10:27:37 本机 |
| clean-clone 复核（m58） | `git archive HEAD`（2f89312；3781 tracked + 2 个文档化的 ignored 资产）= **3783 文件**；副本内 selfcheck 4 源 OK、`pytest tests/test_ui_realscreen.py` 13 passed、`sandbox_gate --fast` **30.6 s 四绿**、`run_demo --fast` exit 0 | `_analysis/m58_clean_clone.md` |
| git | 工作树干净；HEAD = 本文件所在最终提交（`git log -1 --oneline`） | 收尾 |

---

## 5. 计划 vs 实际

- 计划 T0→T0+4:00 配速（M0/M48/M49/M50/M51/M52）：实际 **M48 03:07、M49 03:10、M50 03:15、M51 03:20、M52 03:23** 全部提前完成；m50 拉伸项做了；M52 收口前加了 m52–m55 打磨/交付 + soak。
- 未做（本计划即列为非阻塞/不做）：Control Panel 手册 A 模式真版式、Playback/Menu、0x91/0x21 定名、DISP↔INFO 证实、Status **3 个**只列名字段（#3/#21/#24）的图形、#11 EV 补偿数值（现仅 ± 符号+EV 条）。
- 计划里的「首小时把沙箱垫片入库」做到了（A060 提交）；「全量 510」也拿到了（02:56:56）。

---

## 6. 诚实边界（本轮新增/更新）

1. 路线 A 全部是**宿主 PIL 近似示意**；字段/选项名是手册原文，数值手册示例；非固件像素、非真机截图；DISP 三态/选择屏/LIVE 都是界面演示。
2. Status **23/26** 有近似呈现、**3 项**只列名（`STATUS_LIST_ONLY`：#3 Digital Filter/HDR Capture/Pixel Shift Resolution、#21 Drive Mode、#24 Custom Image）；按手册 p.12 编号图 #2 AE Lock=顶栏星标、#26=右下卡图标+2000、#11=EV 框左上 ±（弱，无数值）；#14 SPOT 与 #23 AF 框位置对调（近似）；Control Panel 是字段索引格非手册版式；Live View 画面是占位（不是取景）；LIVE 是宿主演示键不是真机 K；selection 不做 C/D/E。
3. 真鼠标实点只证明 UI 事件路径；LIVE 首击一次未生效（03:18:19）原因未确认，已记录；camera 15 次点击全过；LIVE 5 次=1 未生效+4 成功；m52/m53 后 status/select sha 变化（探针现算）；m56 后 liveview sha `c17401466729`（竖线右移）。
4. 沙箱：本会话 workspace-write 下需 `sandbox_gate.py`（垫片）；普通环境不需要；不是仓库缺陷。
5. m51 之后 m52/m53 改了渲染：m51 报告记录了旧 sha + 追记新 sha；重跑探针会按新渲染现算。
6. 0x91/0x21 仍无名、DISP↔INFO 仍未定（m47 只增否证）；无实机。
7. 外部独立复核（table-verifier）结论与 m47 一致（28/26/26/4+2 全同、页码 4/4）；diff-reviewer 审查见 `m55_v18_review.md`（无功能 bug；M1–M3 + S 已由 m56 修正，闭环见 `m56_review_fixes.md`）。

---

## 7. 遗留 / 下一步

见 `当前入口-2026-12-17.md` §8：不重开已结案项；可选打磨（Control Panel 真版式、Status 只列名字段图形、Live View HUD 位置、wb_fine 写法）；若继续：Playback（需占位画面 + 入口决策）或 Menu（四向+OK 已有）；soak e60/e61 各 3/3 已入账；全量偶发 faulthandler access-violation 噪声（历史已知，不影响结果）。

---

## 8. 复现

```powershell
$PY = 'C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe'
Set-Location F:\gfx100s-emulator\pentax
& $PY -u _analysis\sandbox_gate.py                    # 全量 518（~7 min；517 passed,1 skipped；四项全通过 + 摘要）
& $PY -u _analysis\sandbox_gate.py --fast             # 四绿（~32 s）
& $PY -m pytest tests -q                              # 测试 **518 项**（1 项按环境跳过；沙箱下需 sandbox_gate / full access）
& $PY -u _analysis\verify_evening.py                  # 9 段 16 项全 OK（带 shim 环境）
& $PY -u _analysis\m41_doc_audit.py                   # 0 未解释
& $PY -u _analysis\consistency_check.py               # 全部一致
& $PY -u run_ui.py --realscreen --screenshot docs\images\k3ii-realscreen-window.png
& $PY -u _analysis\soak\soak_pytest.py --runs 3 --out _analysis/soak/e60 --label e60-v18
```

---

## 9. 提交清单（本轮，从 d37dd26 起）

- `d37dd26` v18.0 自主长程计划：G1 沙箱垫片入库+全量510 → m48 路线A数据更正 → m49 selection第三屏 → m50 Live View(拉伸) → m51 实点 → G6 收口；未执行（T0 待用户）；入口/README 挂指针（2026-12-17 02:43 本机时钟）
- `a060a00` v18 G1：沙箱垫片入库（sandbox_shim + sandbox_gate）+ 全量 510 干净记录（509 passed,1 skipped/378.69s；check_all 四项全通过 418.5s；verify_evening 9段16项 OK；doc audit 0；selfcheck 4源）（2026-12-17 03:02 本机时钟）
- `50f370d` v18 m48 路线A数据/文案更正：PANEL_ITEMS→手册 28 项原文、STATUS #3/#26 补全、caption 页码双标（印刷/PDF）、Control Panel 改称宿主字段索引格、golden 全等测试 510→512（check_all --fast 32.2s 四绿）（2026-12-17 03:07 本机时钟）
- `bb61255` v18 m49 路线A第三屏：Shooting Info Display selection（取景器 4 项原文；DISP/KEY8F 三态循环 status→panel→select→status；仅显示不做 C/D/E）；测试 512→513、--fast 31.7s 四绿（2026-12-17 03:10 本机时钟）
- `de21327` v18 m50 Live View（拉伸项）：26 字段/示例 HUD + 占位画面（非取景）；--realscreen 键条加 LIVE 宿主演示键（矩阵 group0 bit7/开关 0x06，非真机 K）；DISP 三态不变；测试 513→516、--fast 31.7s 四绿（2026-12-17 03:15 本机时钟）
- `8082b68` v18 m51 真鼠标实点复核（--camera 10 遗留键全过+4WD复验；--realscreen DISP 三态+LIVE 进出；LIVE 首击一次异常如实记）+ m48 手册表独立复核 28/26/26/4+2 全同（2026-12-17 03:20 本机时钟）
- `08c2f91` v18 m52 打磨：Control Panel 索引格 wrap_label 折行（28 项完整字段名 ≤3 行，不再截短/--）；+1 测试 → 517；--fast 四绿（2026-12-17 03:23 本机时钟）
- `4ca9f3c` v18 m53 打磨：Status 按手册 p.10 图修（顶栏顺序/ISO 行弧线/EV 标签无 0/#19 ± 图标/卡图标）+ STATUS_LIST_ONLY 5 项只列名 21 项有近似呈现；+1 测试 → 518；--fast 四绿（2026-12-17 03:26 本机时钟）
- `a84d435` v18 m54 交付同步：路线A四屏预览重生成（docs/images 4屏+2×2合图）+ README §0.5.2 + m45 追记；consistency 518 一致（2026-12-17 03:28 本机时钟）
- `56658f4` v18 m55 --realscreen 真窗口截图（798×540 客户区；含 caption 与 LIVE 键条）入 docs/images + README §0.5.2（2026-12-17 03:29 本机时钟）
- `5a8564e` v18 m55 终检：全量 518 → 517 passed,1 skipped/365.73s；check_all 四项全通过 398.2s；verify_evening 16 OK/0 FAIL；doc audit 0；selfcheck 4源 OK（2026-12-17 03:39 本机时钟）
- `d983cfb` v18 m56 独立审查修正：STATUS_LIST_ONLY 3/23 按手册编号图、m51 计数 15 次/4 成功、wrap 字体回退守护、LiveView 竖线右移（sha c174…）、四源/select 补测、入口/README 收口；+soak e60 3/3（2026-12-17 04:06 本机时钟）
- 收口定稿提交（本文件所在，`git log -1 --oneline`）——含 m56 后终检报告、新入口 2026-12-17、收口 v18.0、推进 §12 与 README 终检数字

---

## 10. 变更记录

| 日期时刻（本机） | 版本 | 变化 |
|---|---|---|
| 2026-12-17 02:43 | v18.0 计划 | 计划落盘 + 入口/README 指针（d37dd26） |
| 2026-12-17 03:02–03:39 | v18.0 执行 | G1 a060a00 → m48 50f370d → m49 bb61255 → m50 de21327 → m51 8082b68 → m52 08c2f91 → m53 4ca9f3c → m54 a84d435 → m55 56658f4 → 终检 5a8564e（随后 soak/收口提交见 §9） |