# PENTAX K-3 II 固件模拟器 · 自主长程计划 v18.0（2026-12-17）

> 编制：**2026-12-17 02:34–02:5x 本机时钟**（`Get-Date`）。状态：**规划已落盘，未启动执行**（12-16 20:39 用户叫停收尾后，12-17 02:34 仅要求「创建一份接下来的自主长程任务规划」）。
> 执行窗口由用户下一条指令给定：**T0 = 收到「按计划开始」时的 `Get-Date`**。本计划按 **4 小时单档** 配速（T0 → T0+4:00）；若用户另给截止时刻，以用户为准，只重排时间不换目标。
>
> **执行结果追记（2026-12-17 04:35 本机）**：本计划已于 **02:49:57** 按用户口令启动（T0），**04:18 收口定稿**（m56）；**G1–G6 全部完成并超额**（m48–m56；soak e60/e61 各 3/3）：最终测试 **518 项**（517 passed, 1 skipped / 364.82 s；`check_all` 396.9 s；`verify_evening` 16 OK）。详见 [收口 v18.0](PENTAX-K3II-收口-v18.0-2026-12-17.md)、[当前入口-2026-12-17](PENTAX-K3II-当前入口-2026-12-17.md)、[推进记录](PENTAX-K3II-自主推进-2026-12-17.md)。以下正文是 02:5x 规划时点原文（「未启动执行」「T0 待定」等口径不再适用），保留不改。
> 上一份：[自主长程计划 v17.0](PENTAX-K3II-自主长程计划-v17.0-2026-12-15.md)；最新入口：[当前入口-2026-12-16](PENTAX-K3II-当前入口-2026-12-16.md)；最近一轮：[m46 报告](../_analysis/m46_matrix_menu_keys.md)、[m47 按键名探针](../_analysis/m47_key_unknown_probe.md)、[m47 路线 A 审计](../_analysis/m47_routea_manual_next.md)。
>
> **一句话**：m44–m47 已把「按键正名 + 菜单导航 + 路线 A 两屏」铺好，但 m47 审计发现 **Control Panel 的 28 项字段大半对不上手册**（现有测试只断言 len==28，测不出）。下一棒：先把门禁/全量 510 的环境补齐 → 把路线 A 的「数据（m48）— 第三屏 selection（m49）— Live View（m50，拉伸）」做扎实 → 補实点复核（m51）→ 收口。**不重开已结案逆向**。
> 读法：只看结论读 §0；判断方向读 §3–§4；照着做读 §5–§7；不能吹的看 §9–§11；可直接抄的清单在 §14 附录。

---

## 0. 一页纸

| 问题 | 答案 |
|---|---|
| 现在在哪（2026-12-17 02:34–02:5x 测） | HEAD **`9fc95a6`**；工作树干净（`git status --porcelain` 0 行）；无 python 进程；**510 tests collected**（0.29 s）；**还没有全量 510 的干净记录**。最近干净全量是 m44/m45 后、m46 前 500：**499 passed, 1 skipped / 388.13 s**；`check_all` 不 --fast **四项全通过 421.5 s**（20:29:28，沙箱垫片下）。20:44 m46 末次：`check_all --fast` 33.7 s 四绿、consistency 一致、doc audit 162/162/0、selfcheck 4 源 OK |
| 上一轮（12-16 晚）做到哪 | m44 按键正名 → m45 路线 A 两屏 → m46（四向键/4WOK/MENU 接管 --camera 菜单；旧绑定删；矩阵导航键走固件采样 0x0209BFE8；测试 510）→ m47 两份只读调查（0x91 仍无名；路线 A 审计）。详见 §2 |
| 本轮要解决什么 | ① **G1 门禁可复现**：沙箱垫片从 gitignored refs 入库；全量 **510** 干净记录 + verify/audit/selfcheck；② **G2 m48 路线 A 数据更正**：`PANEL_ITEMS` → 手册 PDF p.14 原文 28 项（现严重不符）、`STATUS_ITEMS` #3/#26 补全、caption 页码双标、修正「版式复刻」失实措辞、补 golden 测试；③ **G3 m49 第三屏**：Shooting Info Display selection（取景器 4 选项），DISP 三态循环，仅显示不假做选择；④ **G5 实点复核**（剩余 10 键 + 三态）；⑤ **G4 拉伸**：m50 Live View 26 字段（新增 LIVE 入口，方可做）；⑥ **G6 收口**/文档 |
| 怎么算完成 | G1–G6（§4）。硬门禁：全量（510→新增）绿、`check_all --fast` 四绿、consistency、doc audit 0、selfcheck 4 源；硬边界：镜像零补丁 / 冻结基线五项 / 推断不写成实测 |
| 怎么防跑偏 | 每任务先写可判定判据与时间盒；时间盒到点就停（§10）；先做「数据更正与可判定测试」，后做「画面观感」；用户叫停时 10 分钟内收尾（§10）|
| 什么时候停 | 用户给定的 T_end；默认按 T0→T0+4:00 配速。到点/叫停 → 收尾门禁 + 文档 + 提交，不空转 |

---

## 1. 现状复核（2026-12-17 02:34–02:5x 本机实测）

| 项 | 值 | 出处/时刻 |
|---|---|---|
| HEAD | `9fc95a6`（m47 只读调查报告）；上一笔 `bcb76ae` m46，`61f82d8` check_all 摘要 | `git log --oneline -8`（02:34:45）|
| 工作树 | 空（0 行） | `git status --porcelain`（02:34:45） |
| 进程 | python 0 个；无 Tk 窗口（20:39:43 已关 `--camera`） | `Get-Process python`；m46 报告 §3 |
| 测试收集 | **510 tests collected in 0.29s** | `pytest --collect-only`（02:35 左右）|
| 最近全量 500 干净 | **499 passed, 1 skipped, 1 warning in 388.13 s**；`check_all` 不 --fast **四项全通过 421.5 s**（20:29:28）；环境=沙箱垫片 | `_analysis/gate_full_20261216_2023.txt`；m46 报告 §1 |
| 最近 --fast 四绿 | 33.7 s（20:44:47）；consistency 一致（510）；`m41_doc_audit` 162/162/0；`--selfcheck` 4 源 OK | m46 终检 |
| 沙箱垫片 | `_analysis/refs/sandbox_site/sitecustomize.py`（**gitignored refs 里，未入库**）+ 工作区 TEMP | m46 报告 §1；本次查文件存在 |
| 未做/未测 | 全量 510 门禁（m46 后没跑）；`verify_evening`（m46 后没跑）；剩余 10 键实点；路线 A 更正/第三屏/Live View | 入口 §8「12-16 晚场续接待办」 |

> 本计划编制时**没有重跑门禁**（只读规划）；上表是 20:29–20:44 的实测，时点已标。**T0 第一件事是重测**。

---

## 2. 进度分析：现在走到哪了

### 2.1 三目标（沿用，不改判）

| 目标 | 状态 | 一句话依据 |
|---|---|---|
| 固件运行 | ✅ | 冻结基线 3,539,094 / 1,247 / 37 / 0 / `Root` 未动；镜像零补丁 |
| 屏幕显示 | ◕ 接近 | 固件字库渲染（像素/文案）已有；**排版/触发/推帧/图标是宿主**；路线 A = 宿主按手册版式的复刻（非固件像素、示例值） |
| 按键映射 | ◕ 部分 | 6 直读键有固件开关名；24 位矩阵 24/24 可寻址；**采样 C-Core 不可达**；事件消费=无消费者；`--camera` 菜单是宿主演示 |

### 2.2 已落地（12-16 晚，m44→m47）

- **m44**（`493cb39`）：S1=SWS 半按、S2=SWR 全按、AF、KEY8F=DISP、KEY90=MENU、KEY91=0x21 未命名；界面标签、`keymap.py` 删 5 条无依据映射。
- **m45**（`e96da66`）：`run_ui.py --realscreen` 路线 A 两屏（Status Screen / Control Panel，480×320；DISP 切页）；截图入库 `docs/images/k3ii-realscreen-*.png`。
- **m46**（`bcb76ae` + `61f82d8`）：全量 500 干净记录；`--camera/--fwmenu` 旧绑定删 → 4WU 上 / 4WD 下 / 4WOK 确认 / MENU 返回上级；第二行 5 个矩阵导航键；`InputBridge.tap_matrix`（固件采样 0x0209BFE8）；直读键只走 S1→mode 3、KEY91→mode 2；测试 500→510；`check_all` 全绿打印 pytest 摘要。
- **m47**（`9fc95a6`，只读）：0x91/0x21 仍无名 + 否证/调用图；**路线 A 审计**（PANEL_ITEMS 与手册严重不符；推荐第三屏；页码口径）。
- **实点**：只实证 **4WD**（20:37:58，白行 1→2）。后续因用户占用桌面/窗口换位失准，10 键未完成。

### 2.3 本轮必须收口的「半成品」

| # | 事项 | 现状 | 本轮处置 |
|---|---|---|---|
| 1 | 全量 510 门禁 | m46 后未跑；垫片在 gitignored refs | **G1**：垫片入库 + 跑全量 + verify |
| 2 | `PANEL_ITEMS` 严重不符 | 漏 6 / 混 5 / #9#10 对调 / #20 拆 2 / 多处截短；测试只断言 len=28 | **G2 m48**：换手册原文 28 项 + golden |
| 3 | `STATUS_ITEMS` #3/#26 截短；caption 页码只写 PDF；Control Panel 「版式复刻」名不副实 | m47 §3.1–3.4 | **G2 m48**（数据/文案必改；版式重排拉伸） |
| 4 | 选择屏第三态 | m45 只有 Status ↔ Control Panel 两态，缺手册 G 流程的第三步 | **G3 m49**：Shooting Info Display selection |
| 5 | Live View 26 字段 | 未做；入口 K 不在 6 直读键 | **G4 m50** 拉伸（新增 LIVE；先定案） |
| 6 | 实点 10 键 | m46 未完成 | **G5 m51** 重试（带守卫） |

---

## 3. 方向判断：为什么是这几条

| 候选 | 预期收益 | 成本/风险 | 判定 |
|---|---|---|---|
| **A. 门禁可复现 + 全量 510** | 下一棒在沙箱里能自己跑干净全量；把「499 passed」这一条补成 510 的口径 | 低（垫片入库 + 一次 ~7 min 全量） | ✅ **P0（最高优先）** |
| **B. 路线 A 数据更正（m48）** | **修真实错误**：Control Panel 字段大半对不上手册，现有测试测不出；黄金测试锁住 | 低–中；手册原文已抽（m47 §3.3） | ✅ **P1（本轮核心）** |
| **C. 第三屏 selection（m49）** | 补全 G 流程 Status→Control Panel→选择屏；唯一用现有 KEY8F 的闭环 | 中；纯显示、可验证 | ✅ **P1** |
| **D. Live View 26 字段（m50）** | 单屏信息量最大、最像「下一块真机屏」 | 中–高（2–4 h 估）；入口需新键；画面只能占位 | ⏳ **拉伸项（时间够才做）** |
| **E. 实点复核（m51）** | 把 4WD 一键的实证扩到 10 键 + 三态；回应「可以用电脑操作点击」 | 低–中（桌面忙就白等；不能造假） | ✅ **P1**（碎片时间试） |
| **F. 继续探 0x91/0x21、DISP↔INFO** | 前两轮（含 m47）已多路否证，无新线索 | 高 | ❌ 不做（无新线索不投入；有线索最多 30 min 时间盒）|
| **G. 重开排版/图标/触发/推帧/按键采样/事件消费** | 多轮负结论 | 高 | ❌ 不重开 |
| **H. Playback / 菜单屏 / Playback Palette** | 另一种「更多的屏」 | 高（50 字段/多模式/无已拍图） | ❌ 本轮不做 |
| **I. 重排 Control Panel 手册版式（A 模式 5 列格）** | 更像手册截图 | 中–高（1.5–3 h 估），收益是观感 | ⏸ 拉伸；不阻塞（先把名字/数据/措辞改对） |

**一句话**：先把「对的」（数据 + 门禁 + 测试）做硬，再添「多一块屏」；观感/版式不抢在前。

---

## 4. 目标与完成判据（G1–G6）

| # | 目标 | 完成判据（可核） | 允许的失败形态 |
|---|---|---|---|
| **G1** | **门禁可复现 + 全量 510** | ① 沙箱垫片从 gitignored refs 复制到**入库**位置（建议 `_analysis/sandbox_shim/sitecustomize.py`）+ 一条可复跑命令（§7.1）；② `check_all.py`（不 --fast）**四项全通过**，pytest 摘要写明 510 collected 的 passed/skipped（期望 509 passed, 1 skipped）；③ 同环境 `verify_evening.py` 9 段 16 项全 OK、`m41_doc_audit` 0、`consistency_check` 一致、`run_ui --selfcheck` 4 源 OK、`run_demo --fast` exit 0；④ 结果写 `_analysis/m48_gate_env.md` + 提交 | 全量若因环境仍挂，记下错误原样；不得改测试迁就 |
| **G2** | **m48 路线 A 数据更正** | ① `PANEL_ITEMS` 逐字 = 手册 PDF p.14 的 28 项（§14 附录 A）；新增 golden（== MANUAL_PANEL_28）；`STATUS_ITEMS` #3/#26 改手册原文（其余 24 项不动）；② caption/相关常量**双标**「印刷 p.X（PDF p.Y）」（状态：印刷 p.10/PDF p.12；面板：印刷 p.12/PDF p.14）；Control Panel 「版式复刻」的失实措辞改正（改叫字段索引 / 或重排）；③ 相关测试 + `check_all --fast` 四绿、consistency 一致；④ `_analysis/m48_routea_corrections.md` + 提交 | 版式重排/大改渲染可不做（列拉伸）；数据与措辞必须改 |
| **G3** | **m49 第三屏：Shooting Info Display selection** | ① `render_info_select()` 480×320（状态屏为底 + 居中浮层 + 4 个选项图标）；常量取手册 PDF p.15 原文：`("Status Screen","Electronic Level","Display Off","Electronic Compass")`，另存 Live View 2 项常量；② `KEY8F` 三态循环 `status→panel→select→status`，每态 caption 带手册页 + 宿主绘制/示意；`info["page"]` 更新；③ 只显示、不做 C/D/E 假选择；④ 测试：三态循环、4 项原文 golden、480×320、其它键 False、既有两态测试改三态；`check_all --fast` 四绿；⑤ 报告 + 提交 | 若只做到文字/标签层（图标近似）仍算达成；不要宣称像素级 |
| **G4** | **m50 Live View（拉伸）** | ① `render_liveview()` 480×320：26 字段 golden 清单（§14 附录 B）+ 示例值（P/AWB/HDR AUTO/1/2000/F2.8/1600/99999/+1.7EV/±0EV/RAW…）+ 「Live 画面占位，示意」标注；② 入口：按键条加 **LIVE**（固件矩阵 group0 bit7、开关 0x06、CSwitchTestMode 名 LIVE）作为宿主演示键（`handle_key("LIVE")` toggles）；**不得拿别的键假装 K**；③ 测试 + caption/边界；④ 报告 + 提交 | 时间不够就**不做**（不要半成品提交）；明确登记为「未做」 |
| **G5** | **实点复核** | ① 剩余 10 键（4WU/4WL/4WR/4WOK/MENU/S1/S2/DISP/AF/KEY91）逐键记录：真鼠标结果（成功 / 未完成 / 失败）+ frame mtime + 白行；② 三态 DISP 循环实点（G3 落地后）；③ 脚本带守卫（点前 `WindowFromPoint==TkChild` 且 `GetForegroundWindow==Tk`；动态取 key_canvas 子窗矩形）；④ 报告 `_analysis/m51_click_evidence.md` | 桌面被占用 → 如实写「未完成」，**不得把错位点击当证据**（m46 的 4WR 教训） |
| **G6** | **收口** | ① 新测试数同步：入口文档与 README 里**第一个** `**N 项**` 改到实测数；② `当前入口-2026-12-17.md`、`收口-v18.0-2026-12-17.md`、`自主推进-2026-12-17.md` 按需；README 指针；③ 终值门禁重跑（§9）；④ 树干净；⑤ 最终提交（`Get-Date` 现算时刻）；⑥ 中文汇报 | 时间不够砍低优，保门禁与收口 |

---

## 5. 主线任务与步骤

### P0（T0 → T0+0:20）：复核 + 垫片入库 + 全量 510

1. **状态复核**：`Get-Date`；`git rev-parse --short HEAD`（期望 `9fc95a6`）；`git status --porcelain`（空）；`Get-Process python`（0）；`pytest --collect-only`（510）。
2. **把沙箱垫片入库**（m46 的教训：它现在只在 gitignored `_analysis/refs/`，下一会话/下一机器找不到）:
   - `_analysis/refs/sandbox_site/sitecustomize.py` → **复制**到 `_analysis/sandbox_shim/sitecustomize.py`（内容：把 `os.mkdir` 显式 `mode` 强制 0o777，继承 ACL）；
   - 加一条用法：建议 `_analysis/sandbox_gate.ps1`（设置 `PYTHONPATH` = shim 目录，`TEMP/TMP` = `_analysis/refs/pytest_tmp_gate`（或工作区内目录），跑 `$PY -u _analysis\check_all.py "$@"`）——**仅本机 DSH workspace-write 沙箱需要**，写清「不是仓库缺陷、不改测试」。
   - **先起全量 gate**（后台 job，日志 `_analysis/m48_gate_full_<时刻>.txt`；约 7 min，跑时不改源码）。
3. **等全量的同时**读 m47 报告与 `realscreen.py`/其测试，列 m48 改动清单（只读）。
4. **全量出来后**：记 摘要（passed/skipped/耗时）、`verify_evening`（同 shim 环境）、`m41_doc_audit`、`consistency`、`selfcheck`、`run_demo --fast` → `_analysis/m48_gate_env.md`；提交（「v18.0 计划 + 沙箱垫片入库 + 全量 510 门禁」）。
   - 注：`verify_evening.py` 里 pytest 子集也吃 TEMP/PYTHONPATH 环境 → 记得带着 shim 环境跑。
5. 写首个 `docs/PENTAX-K3II-自主推进-2026-12-17.md` 小节 + 提交。

### m48（T0+0:20 → T0+1:15）：路线 A 数据更正（G2）

1. **改 realscreen.py 数据**：
   - `PANEL_ITEMS` 替换为 §14 附录 A 的 `MANUAL_PANEL_28`（逐字，去页码；大小写/斜杠都照手册）。
   - `STATUS_ITEMS[2] = "Digital Filter/HDR Capture/Pixel Shift Resolution"`；`STATUS_ITEMS[25] = "Operation guide, and number of shots during Multi-exposure, Interval Shooting or Interval Composite"`。
   - 可选小修：`STANDBY_EXAMPLE["wb_fine"]` 与 `"G1A1"` 的两处写法对齐；注释里「手册 p.12 状态屏」等 加「印刷 p.10（PDF p.12）」。
2. **改 caption / 文案（双标）**：
   - 状态屏：`按官方手册 印刷 p.10（PDF p.12）版式复刻 …`（或等价中文）；Control Panel：`…印刷 p.12（PDF p.14）…`；
   - 把「Control Panel 按 p.14 **版式复刻**」改成「按手册 p.14 的 28 项字段表绘制的**索引格**（宿主绘制；非手册版面）」之类的实话（4×7 等格不是手册版式；m47 §3.4）；`render_panel` 的 `"1-28 = manual p.14"` 也改印/PDF 双标并标「宿主加注」；`"Control Panel"` 画面标题是宿主加的 → 标注。
   - 若顺手做「版式重排 A 模式」→ 属拉伸（§3-I），别阻塞。
3. **测试**：新版 `tests/test_ui_realscreen.py`：
   - golden `PANEL_ITEMS == MANUAL_PANEL_28`（建议把 MANUAL_PANEL_28 也放模块里或测试里直接常量）；`STATUS_ITEMS` 26 项 exact（#3/#26 断言）；
   - caption 含「印刷 p.10」「PDF p.12」「印刷 p.12」「PDF p.14」；
   - 既有 480×320 / example_values / 不碰 machine / run_ui 接线 保持。
4. **派生**：`run_ui.py --realscreen` 的 help/模式文字里若有页码或版式措辞 → 同步；`README/入口` 的路线 A 描述同步。
5. 跑：相关 pytest → `check_all --fast`（四绿）→ consistency → 提交；写报告 `_analysis/m48_routea_corrections.md`。

### m49（T0+1:15 → T0+2:00）：第三屏 selection（G3）

1. 在 `realscreen.py` 加：
   - 常量：`INFO_SELECT_VIEWFINDER = ("Status Screen", "Electronic Level", "Display Off", "Electronic Compass")`；`INFO_SELECT_LIVEVIEW = ("Standard Information Display", "No Information Display")`（手册 PDF p.15 / 印刷 p.13 原文，m47 §2.1）；
   - `render_info_select(width=480, height=320)`：以 `render_status()` 为底（或压暗）→ 居中圆角浮层 + 标题（示例 "Status Screen"）+ 4 个简单图标（网格/水平仪/斜杠框/罗盘）——近似，非像素级；
   - `RealStatusSource`：加页 `"select"`；`handle_key("KEY8F")`：`status→panel→select→status`；`_render` 显式三分支；每个 page 的 caption、info["page"]、info["source"] 更新；`example_values` 保持 True（仍为示意）。
   - **不做** C/D/E 选择；不绑 KEY90/KEY91 到选择；在注释/报告写清。
2. 测试：3 次 KEY8F 回 status；4 项原文 golden（逐字 `==`）；`render_info_select()` 返回 480×320；title/caption 含 "Shooting Info Display" + 印刷/PDF 页；其它键返回 False 保持。
3. 旧测试改：`test_disp_toggles_status_and_control_panel` 原「两下回 status」→ 新三态（或重命名）。
4. 文档：`run_ui --realscreen` 的 help/模式文字 mention 三态；README/入口；报告 `_analysis/m49_info_select_screen.md`；提交。

### m50（T0+2:00 → T0+3:15）：Live View 26 字段（G4，拉伸）

**先定入口，再动手**。建议：从固件矩阵 group0 bit7 = LIVE（开关 0x06；CSwitchTestMode 名 LIVE，d_keysemantics §2.1/§3）在 `--realscreen` 键条新增宿主演示的 `LIVE` 键（`MATRIX_KEYS` + keylabels 扩展；`handle_key("LIVE")` 切入/退出 Live View 页）。**必须标注**：这是「宿主演示入口」；手册上这个键是 Live View/REC button (K)。
- 若加 `MATRIX_KEYS["LIVE"]=(0,7)`：`tests/test_ui_matrix_keys.py` 的精确相等断言要同步改（这是预期变化，不是回归破坏）。
- `render_liveview()`：480×320；26 项字段清单 §14 附录 B；示例值；Live 画面用「示意占位」+ 文字（如 "LIVE VIEW — 画面示意（宿主占位）"）；不冒充相机画面。
- `RealStatusSource` 页集合、`handle_key("LIVE")` 切换 + 退出；caption 写「印刷 p.11（PDF p.13）」+ 宿主复刻/示例值；`info["page"]=="liveview"`。
- 测试：26 项 golden；480×320；LIVE 键切换；其它键行为不变；caption。
- **止损**：到 T0+3:15 若还没做到测试绿 → 停，回退未完成的 Live View 改动（`git checkout --` 相关），保留记录「未做」；不提交半成品。
- 报告 `_analysis/m50_liveview_screen.md`；文档；提交。

### m51（T0+3:15 → T0+3:45）：实点复核 + 收尾缓冲

- 从 m46 的教训与脚本（`_analysis/refs/m46_click_focus2.py` 思路，未入库）重写一个入库的探针 `_analysis/m51_click_probe.py`：
  - 动态 `EnumChildWindows` 找 `key_canvas` 的 TkChild（client 640×132；新键条会变化 → 用 `winfo` 等宽高条件/或按 `TkChild`+尺寸匹配）；
  - 屏幕点 = 该子窗 `GetWindowRect` + client 坐标（6 列：x=56/161/266/371/476/581；两行：y=35/98）；
  - 点前：`GetForegroundWindow()==0x130AB0`（主 Tk）且 `WindowFromPoint==TkChild`；否则先 `ShowWindow(6)`→`ShowWindow(9)`→`SetForegroundWindow` 再验，最多 2–3 次；
  - 点后 1.9s 读 `_analysis/frame_ui.png` 的 mtime+白行；
  - 不满足守卫 → **不点**，记「未完成」。
- 实点目标：4WU↑/4WD↓ 选行变化；4WOK→子页；MENU→根；S1/S2/DISP/AF/KEY91/4WL/4WR 不改页；若 G3 落地 → `--realscreen` 三次 DISP 循环三态（用 CUA 截图核 caption）。
- 记 `_analysis/m51_click_evidence.md`（表：键/时刻/结果/mtime/白行）；失败也写。
- 若时间宽裕（T0+3:45 后）→ soak e60 3/3（`_analysis/soak/soak_pytest.py` 前例）可作加分；否则不做。

### 收口（T0+3:45 → T0+4:00）

见 §6 M52 与 §9 门禁。写 `当前入口-2026-12-17` / `收口 v18.0` / `自主推进-2026-12-17`；更新 README 顶部指针；最终提交；汇报。

---

## 6. 里程碑与配速（相对 T0；最坏配速；可提前，不可默默延后）

| # | 时间窗 | 内容 | DoD |
|---|---|---|---|
| **M0** | T0–T0+0:20 | 复核 + 垫片入库 + 起全量 510 + 记录 | 全量绿 + 四项 + verify；提交 |
| **M48** | T0+0:20–T0+1:15 | 路线 A 数据更正（G2） | golden 测试；fast gate 绿；提交 |
| **M49** | T0+1:15–T0+2:00 | Selection 第三屏（G3） | 三态循环测试；提交 |
| **M50** | T0+2:00–T0+3:15 | Live View（G4，拉伸） | 26 项 golden + 入口 + 测试；到点不成则停 |
| **M51** | T0+3:15–T0+3:45 | 实点复核（G5）+ 缓冲 | 表 + 报告；未完成也入账 |
| **M52** | T0+3:45–T0+4:00 | 收口：终值门禁 + 文档 + 提交 | 七项门禁；树干净；汇报 |

**优先级（冲突时按此砍）**：G1 → G2 → G3 → G5 → G4 → 其它（soak/版式重排）。
**若用户给更长窗口（如 6h）**：只在 G1–G3 全绿后，再投入 Live View 的**版式打磨**（26 项位置/图标）与 **soak e60 3/3**；不因此重开逆向。

---

## 7. 关键操作方法

### 7.1 沙箱下的全量门禁（本会话必须）

原因（m46 §1）：本会话 file policy=workspace-write。Python 3.13 在该沙箱里 `os.mkdir(path, mode=0o700)` 造出的目录连本进程 `os.scandir` 都 `PermissionError`；pytest 的 `TempPathFactory.getbasetemp` 硬编码 `mkdir(mode=0o700)` → 所有 tmp_path 用例 error（24 个）。**不是仓库缺陷**。

```powershell
$PY = 'C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe'
Set-Location F:\gfx100s-emulator\pentax
# 垫片（入库后路径；20:21 的原件在 _analysis\refs\sandbox_site\sitecustomize.py，gitignored）
$env:PYTHONPATH = 'F:\gfx100s-emulator\pentax\_analysis\sandbox_shim'   # 或 refs\sandbox_site
$env:TEMP = 'F:\gfx100s-emulator\pentax\_analysis\refs\pytest_tmp_gate'
$env:TMP  = $env:TEMP
New-Item -ItemType Directory -Force -Path $env:TEMP | Out-Null
& $PY -u _analysis\check_all.py              # 不 --fast：四项全量（约 7 min）+ 摘要行
```

- 期望：`[OK] pytest 全量` + `pytest 摘要：... passed, ... skipped ...` + 其余三项 OK + 「四项检查：全部通过」。
- 500 时的实测：`499 passed, 1 skipped, 1 warning in 388.13s` / 总 421.5s（20:29:28）。**510 的 passed/skipped 以 T0 实测为准**。
- 全量时**不要改源码**；用后台 job/脱管，日志写 `_analysis/*.txt`（gitignored）；到点轮询。
- 需要 shim 的还有：`verify_evening.py`（其 pytest 子集）、任何带 `tmp_path` 的 pytest。`check_all --fast` 不跑 pytest 全量，但 consistency 内部 collect-only 不吃 tmp → 一般不需要；带了也无害。
- 若 shim 不生效：先确认 `PYTHONPATH` 里是含 `sitecustomize.py` 的目录且 Python 能 import（`python -c "import sitecustomize; print(sitecustomize.__file__)"`）。

### 7.2 路线 A 改法要点（数据/页码）

- 页码口径：**PDF=手册印刷页+2**。Status Screen 字段表在 **PDF p.12（印刷 p.10）**；Control Panel 在 **PDF p.14（印刷 p.12）**；Shooting Info Display selection 在 **PDF p.15（印刷 p.13）**（缩略图在 PDF p.12）；Live View 在 **PDF p.13（印刷 p.11）**。
- 原文清单见 §14 附录 A/B；出处行号在 m47 §3.2/§3.3/§2.2。
- 改文案时保持现有 caption 的「宿主绘制」「非固件像素」「手册示例」词根（测试会查）。
- `tests/test_ui_realscreen.py` 里 `test_realscreen_does_not_touch_machine` 要求 realscreen.py 源码不 import unicorn/machine；新代码仍纯 PIL。
- 不要把旧 m45 报告改成新事实：只在 m45 里面加更正块；m47 报告只读不改（可引用）。
- 新加 `render_info_select` / `render_liveview` 之类函数要注意 `_demo(outdir)` 是否扩展（可顺手存预览图到 `_analysis/refs/` 不入库；`docs/images/` 的 png 可入库，若想给截图）。`docs/images` 在 doc audit 的 SKIP_DIRS。

### 7.3 实点复核（Win32，真鼠标）

- `cua` 只能当窗口观察/截图（CUA window.click 对 Tk 无效；CUA activate 这次返回 FOREGROUND_DENIED）；**真点**用 Win32：`user32.SetCursorPos(x,y)` + `mouse_event(2/4)`。
- 本机实况：桌面可能被用户占用；`SetForegroundWindow` 可能返回 0；`SetWindowPos(HWND_TOPMOST)` 返回 1 却 exstyle 不变；`show()` 不保证抬前。m46 唯一成功招：同进程内 `ShowWindow(hwnd,6)`（minimize）→ sleep 0.35 → `ShowWindow(hwnd,9)`（restore）→ `SetForegroundWindow` → 校验。
- **每次点前守卫**（缺一不可）：`GetForegroundWindow()==TkTopLevel hwnd` 且 `WindowFromPoint(点)` 的 class=="TkChild" 且 `GetAncestor(wh, GA_ROOT)==主窗`。不满足就**不点**、记未完成。
- **坐标必须动态**：minimize/restore 后窗口会换位/改宽（m46: 855→760）。每次重取 `EnumChildWindows` 中 client 640×132 的 TkChild = key_canvas → `GetWindowRect` + 按当前 key_order 的 grid 中心（6 列 x≈56/161/266/371/476/581；两行 y≈35/98；加 LIVE 后会变，要从实际布局推）。
- 点后 1.9s 读 `_analysis/frame_ui.png`（384×288）：6 条带白像素占比 → 哪条是白行（selected）；mtime 变化。
- **m46 教训**：错位点击也会让选中变化 → 不能把「选行变了」直接归给你以为的那个键；要同时核对「本次点到了哪个按钮」（可以读 CUA 截图/status 文）。若不确定 → 记未完成。
- 5h49m 过去，桌面状态未知 → T0 重新 CUA 检查（`cua.getCapabilities`, `listApps`, getWindows, screenshot）。

### 7.4 文档 / 测试数一致性

- consistency 取 `docs/PENTAX-K3II-当前入口-*.md` **日期最新**那份 + README 里**第一个** `**N 项**`（当前 510）。
- **加测试后必须同步两处**（入口文档 + README 第一个 `**N 项**`），否则 consistency 红。当前：def test 数 496，pytest collected 510。
- 新入口文档若写新日期（`当前入口-2026-12-17.md`）→ consistency 自动取它；**记得把「测试 **N 项**」写进去**。
- 改完文档跑 `consistency_check.py`；改旧报告只加「更正块」，不动旧原文；跑 `m41_doc_audit.py` 确认 0 未解释（写计划/新报告时别照抄 E54 旧错误短语）。

### 7.5 探针/证据纪律

- 每条新结论要：脚本 + 实测输出 + 报告 + 可复跑命令；**推断不写成实测**。
- 路线 A 所有屏幕：caption/README 里写清「宿主绘制 · 手册版式/字段示意 · 示例值 · 非固件像素」。
- 实点只是「UI 事件路径」的证据，不是固件行为证据。
- 不改镜像（`p0_image.bin`）、不动 `_checkpoints/boot.k3s` 和冻结基线五项（3,539,094 / 1,247 / 37 / 0 / `Root`）。
- 提交消息时刻用 `Get-Date` 现算拼入；提交前 `git status --porcelain` 看清。

---

## 8. 并行分工（Agent Teams，用得少而准）

**原则**：root 做所有代码/测试/文档/提交 + 真鼠标（子代理不能申请系统输入 → 实点只能 root 做）。子代理做**只读审查/资料核对**，交付报告 + 复现命令，不准改 `k3ii/`、`tests/`、`docs/`。

| 角色 | 任务 | 写域（共享任务） | 时点 | 硬约束 |
|---|---|---|---|---|
| **root（lead）** | G1–G6 的所有代码/测试/文档/提交；CUA+Win32 实点；集成与终检 | 全部 | 全程 | — |
| **table-verifier** | 用 `_analysis/refs/k-3-2.txt`/页图 独立复核附录 A/B 的 28 项 / 26 项原文、页码、selection 4+2 标签；给逐项行号；挑战 m47 的转写 | `_analysis/m48_manual_tables_verify.md` | m48 起（T0+0:20） | 只读；不改源码/不跑回测（可跑只读脚本）|
| **lv-designer** | Live View 26 字段的版面分区（据 PDF p.13 图）→ 坐标草图 + 优先级（哪些字段必画）；给 root 可直接照的清单 | `_analysis/m50_liveview_layout.md` | m50 前（T0+1:30 起） | 只读；不改源码 |
| **diff-reviewer** | 在 m48/m49 提交前，对照 m47 报告审 diff：测试是不是只测了数量、有没有把推断写成实测、caption 是否诚实；列问题 | 只读；给消息 | 每个里程碑前 | 不改文件 |

- 共享任务板：按需 `team_task_create`（写 `write_scopes`）→ 子代理 claim → complete；root 收尾前 `list_agents` 确认没有 running、`team_task_list` 确认 completed。
- 不要为了「有团队」多开人：写域必须无重叠；不让子代理跑重 CPU（全量 pytest 时不要并行重判读）。
- 子代理结论仍要 root 复核后才入账（报告出来 → root 读 → 引用/修正）。

---

## 9. 门禁与纪律

| 检查 | 命令（本会话带 shim 环境，见 §7.1） | 通过线 |
|---|---|---|
| 快速门禁 | `& $PY -u _analysis/check_all.py --fast` | 四项全绿（~33–34 s） |
| 全量 | `& $PY -u _analysis/check_all.py` | 四项全通过 + pytest 摘要；起步 510（509 passed,1 skipped 待 T0 实测）|
| 一条命令复核 | `& $PY -u _analysis/verify_evening.py` | 9 段 16 项全 OK、exit 0（m46 后待重测）|
| 文档审计 | `& $PY -u _analysis/m41_doc_audit.py` | 0 未解释 |
| 一致性 | `& $PY -u _analysis/consistency_check.py` | 全部一致（测试数 = 实测 collected）|
| UI 自检 | `& $PY -u run_ui.py --selfcheck` | 4 源全 OK、exit 0 |
| 演示 | `& $PY -u run_demo.py --fast` | exit 0 |
| 冻结基线 | `tests/test_run_profiles.py` | 3,539,094 / 1,247 / 37 / 0 / `Root` 不许变 |
| 工作树 | `git status --porcelain` | 收尾空 |

**每小时（或每里程碑）复合确认 6 步**：① `Get-Date`；② `git status` + `git log -1`；③ 门禁（动过 k3ii/tests → check_all --fast + 相关 pytest；每个里程碑后跑全量）；④ 写 `docs/PENTAX-K3II-自主推进-2026-12-17.md` 小节；⑤ 提交（时刻现算）；⑥ 对照 §6 里程碑复确认方向。

**不要做**：在 pytest 全量跑动时改源码；用会被会话终止杀死的后台 job 跑长任务（用 `tools.pwsh run_in_background` 并在本 turn 内轮询是 m46 成功经验；脱管 Start-Process 被 harness 树杀过）；给 `pytest` 传双 `-q`（会吞 summary；`check_all` 内部 `-o addopts=` 清空，别手改）。

---

## 10. 风险与止损

| 风险 | 触发 | 动作 |
|---|---|---|
| 沙箱 tmp_path 又挂 | 全量 24 errors PermissionError | 确认 shim 在 PYTHONPATH + TEMP 在工作区；读 m46 §1；不改测试 |
| 全量 pytest 长/中断 | >8 min 无结果 / 会话中断 | 后台 job + 日志；中断后重测并只写实测；不把旧数字当新 |
| 桌面被用户占用 / 前台锁 | WindowFromPoint 非 TkChild 或 fg≠Tk | 不点；守卫失败就记未完成；重试≤3 次；不把错位点击当证据 |
| 窗口换位/改宽（m46） | minimize/restore 后 rect 变 | 每次动态取 key_canvas rect；不用固定屏幕坐标 |
| 改测试把数量断言放松 | 只 `len(PANEL_ITEMS)==28` 的旧坑 | 必须 golden 全等（`== MANUAL_PANEL_28`）；reviewer 检查 |
| Live View 拖时 | T0+3:15 仍未测试绿 | 停、回退、记「未做」；不半成品提交 |
| 新测试数没同步 | consistency FAIL | 改入口 + README 第一个 `**N 项**` 再跑 |
| 会话挂起/叫停 | 无消息/用户说停 | 每步小提交 + 结论落盘；叫停后在 10 分钟内：停进程→重测门禁→写收口/入口→提交→汇报 |

**用户此刻叫停的收尾清单（若中途收到「暂停」）**：① 杀后台 job / 关窗（确认 `Get-Process python` 0）；② `git status` 看改动 → 要么完成并验证提交，要么回退到上一个绿 commit；③ `check_all --fast` + consistency；④ 写当前入口/报告一句话「停在哪个 G」；⑤ 提交 + 汇报（含「哪些未完成」）。**不把没验证的东西写在最终状态里**。

---

## 11. 明确不做（本轮）

1. 不重开已结案：P0 / 第二核卡点 / 排版（作为自然 UI）/ 图标 / 触发 / 推帧 / 按键采样（C-Core）/ 事件消费 / 116 服务槽 / 设备中断建模 / cache 时序。
2. 不硬猜 0x91/0x21 的名字；DISP↔INFO 仍必须写「推断、未实机证实」。
3. 不把路线 A 宿主绘制称作固件像素 / 真机截图 / 机内真值；示例值必须标「手册示例」。
4. 不做假交互：selection 屏的 C/D/E 选择、四向选择不实现（除非有手册/固件依据且用户同意）；不拿别的键假称 K。
5. 不改历史报告正文（只加更正块）；不删旧证据脚本；不改镜像/检查点/冻结基线。
6. 不引入新依赖/联网搜（web_search 401 别依赖；手册与材料已本地）；不重跑图集重建之类的无关活。
7. 不为了凑测试数写无意义断言；不把「len==28」当验证。
8. 不做 Playback / 菜单 / 回放面板（本轮）；不碰版式重排（拉伸项）除非时间富余。

---

## 12. 交付物

| # | 交付 | 文件（建议） |
|---|---|---|
| 1 | 本计划 | `docs/PENTAX-K3II-自主长程计划-v18.0-2026-12-17.md` |
| 2 | 沙箱垫片（入库） + 用法 | `_analysis/sandbox_shim/sitecustomize.py`、`_analysis/sandbox_gate.ps1`（或文档）|
| 3 | 全量 510 门禁记录 | `_analysis/m48_gate_env.md`、`_analysis/m48_gate_full_*.txt`（日志，gitignored）|
| 4 | m48 报告 | `_analysis/m48_routea_corrections.md` |
| 5 | m49 报告 | `_analysis/m49_info_select_screen.md` |
| 6 | m50 报告（若做） | `_analysis/m50_liveview_screen.md` |
| 7 | 实点报告 | `_analysis/m51_click_evidence.md` |
| 8 | 每小时记录 | `docs/PENTAX-K3II-自主推进-2026-12-17.md` |
| 9 | 收口 + 入口 | `docs/PENTAX-K3II-收口-v18.0-2026-12-17.md`、`docs/PENTAX-K3II-当前入口-2026-12-17.md`（若做新入口）、README 指针 |
| 10 | 复核 | `tests/test_ui_realscreen.py` 更新 + 新增测试；`check_all --fast`；全量；verify；consistency；doc audit；selfcheck |
| 11 | 代码 | `k3ii/ui/realscreen.py`、`run_ui.py`、`tests/...`（视 G4 是否做：`keylabels.py`/`keypad.py`/矩阵测试）|

---

## 13. 立即开工（T0 第一小时动作）

```powershell
$PY = 'C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe'
Set-Location F:\gfx100s-emulator\pentax
Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
git rev-parse --short HEAD; git status --porcelain; (Get-Process python -ErrorAction SilentlyContinue | Measure-Object).Count
& $PY -m pytest --collect-only 2>&1 | Select-Object -Last 1   # 期望 510
# 1) 先把垫片入库(复制) + 起全量(后台)：
#    copy _analysis\refs\sandbox_site\sitecustomize.py → _analysis\sandbox_shim\sitecustomize.py
#    $env:PYTHONPATH=…\sandbox_shim; $env:TEMP/TMP=…\refs\pytest_tmp_gate
#    & $PY -u _analysis\check_all.py   （后台，日志 _analysis\m48_gate_full_<时刻>.txt）
# 2) 等全量时 · 只读：读 m47_routea_manual_next.md §3.3/§3.4 + realscreen.py + tests → 列改动
# 3) 全量出来 → verify_evening / doc_audit / consistency / selfcheck / demo --fast → 记 m48_gate_env.md → 提交
# 4) 进入 m48
```

**顺序**：① 读本计划 + 复核（§1）→ ② 垫片入库 + 全量 gate → ③ m48 → ④ m49 → ⑤ m50（时间够）→ ⑥ m51 实点 → ⑦ 收口门禁 + 文档 + 汇报。**每个里程碑一个提交**（时刻 `Get-Date` 现算）。

---

## 14. 附录

### A. 手册 PDF p.14（印刷 p.12）Control Panel：28 项原文（m47 §3.3；txt 805–992，去页码）

```python
MANUAL_PANEL_28 = (
    "Function name", "Setting", "Card slot number",
    "Number of recordable still pictures/Movie recordable time",
    "ISO AUTO Setting", "Highlight Correction", "Shadow Correction", "Digital Filter",
    "HDR Capture", "Pixel Shift Resolution", "High-ISO NR", "Slow Shutter Speed NR",
    "Distortion Correction", "Peripheral Illumination Correction", "AF Assist Light",
    "AF Mode/Contrast AF", "Focusing area (AF point)/Focus Peaking", "Memory Card Options",
    "File Format", "JPEG Recorded Pixels and Quality Level/Movie Recorded Pixels",
    "Shake Reduction/Movie SR", "AA Filter Simulator", "Exposure Setting",
    "Recording Sound Level", "Playback Sound Volume", "Framerate",
    "Current date and time", "Destination",
)
```

- 现 `PANEL_ITEMS` 的错（m47 §3.3）：漏 High-ISO NR / Slow Shutter Speed NR / Distortion Correction / Peripheral Illumination Correction / AF Assist Light / AA Filter Simulator；混入 Drive Mode / Flash Mode / White Balance / Custom Image / Focus Method（非面板项）；#9 #10 对调；#20 拆 2 槽；多处截短；#26 Frame rate 拼写。**不得只改 len 断言**。
- 版式现实：手册 p.14 是 3 套模式面板（5 列格等），不是 4×7 等格 → 当前画面只是宿主字段索引/图例（m47 §3.4）。要么改称呼，要么重排（拉伸）。

### B. 手册 PDF p.13（印刷 p.11）Live View 26 字段（m47 §2.2，txt 688–750）

1 Exposure Mode · 2 Flash Mode · 3 Drive Mode · 4 White Balance · 5 Custom Image · 6 Digital Filter/HDR Capture/Pixel Shift Resolution · 7 Wireless LAN status · 8 GPS positioning status · 9 AE Metering · 10 Shake Reduction/Horizon Correction/Movie SR · 11 Battery level · 12 Temperature warning · 13 Electronic Level (horizontal tilt) · 14 Electronic Level (vertical tilt) · 15 Histogram · 16 EV Compensation · 17 EV bar scale · 18 Operation guide · 19 AE Lock · 20 Shutter speed · 21 Aperture value · 22 Sensitivity · 23 File Format · 24 Card slot number in use · 25 Image storage capacity · 26 Face detection frame (when [Contrast AF] is set to [Face Detection])

- 示例值：P、AWB、HDR AUTO、1/2000、F2.8、1600（ISO AUTO）、99999、+1.7EV、±0EV、RAW 等（PDF p.13 图）。
- 入口：手册 p.35「按 K = Live View/REC；再按 K 退出」。K 不在现有 6 直读键；固件矩阵 group0 bit7 = LIVE（开关 0x06，CSwitchTestMode 名 LIVE）可作宿主演示入口。

### C. 第三屏选择项原文（PDF p.15 / 印刷 p.13，txt 999–1045）

- 取景器 4 项：`Status Screen`、`Electronic Level`、`Display Off`、`Electronic Compass`
- Live View 2 项：`Standard Information Display`、`No Information Display`
- 手册说明：控制面板显示时按 G → 进入选择屏；C/D 选、E 确认；**不是同一屏 6 项**。我们的实现只显示取景器 4 项版（有 p.12 缩略图）；**不做选择**。

### D. 页码映射（PDF = 印刷 + 2）

| 内容 | PDF | 印刷 |
|---|---|---|
| Monitor Display / Status Screen | p.12 | p.10 |
| Live View | p.13 | p.11 |
| Control Panel | p.14 | p.12 |
| Shooting Info Display selection | p.15 | p.13 |
| Playback Mode（未做） | p.16 | p.14 |

### E. m46 实点方法残留（可抄）

- 主窗 hwnd 找法：`cua.listApps → getApp(python id) → getWindows()`（hwnd=windowId 字符串→int）；本机 m46 时 hwnd 0x130AB0，但**每次重新取**。
- key_canvas TkChild：`EnumChildWindows(main)` 里 class=="TkChild" 且 `GetClientRect` = (640×132)（m46 无 LIVE 时）。`grid_rects(11,(0,0,640,132),columns=6,gap=6,pad=6)` → 按钮中心公式见 §7.3。
- 守卫+click 的脚本原型（未入库）：`_analysis/refs/m46_click_focus2.py`（动态 rect 版）、`m46_click_focus.py`（固定坐标版，勿用）。
- 证据文件：`_analysis/frame_ui.png`（384×288；6 条带白像素占比）+ mtime。开窗：`& $PY run_ui.py --camera` 放后台 job；收尾杀 job + 确认 python 0。

### F. 关键文件/指针

- 最近报告：[m46](../_analysis/m46_matrix_menu_keys.md) · [m47 key](../_analysis/m47_key_unknown_probe.md) · [m47 route-a](../_analysis/m47_routea_manual_next.md) · [m45](../_analysis/m45_realscreen_and_clicks.md) · [m44](../_analysis/m44_keys_real_display.md)
- 当前入口：[当前入口-2026-12-16](PENTAX-K3II-当前入口-2026-12-16.md) · [保真度清单-2026-12-15](PENTAX-K3II-保真度清单-2026-12-15.md) · [迁移交接-2026-12-16](PENTAX-K3II-迁移交接-2026-12-16.md) · [v17.0 计划](PENTAX-K3II-自主长程计划-v17.0-2026-12-15.md)
- 材料：`_analysis/refs/k-3-2.txt`（手册文本，120 页）、`_analysis/refs/k-3-2.pdf`、`_analysis/refs/pages/p10..p21.png`（**gitignored，本机有**）

---

## 15. 变更记录

| 日期时刻 | 版本 | 变化 |
|---|---|---|
| 2026-12-17 02:34–02:5x（本机） | v18.0（规划版） | 新建。现状复核（只读：HEAD 9fc95a6 / clean / 510 collected / 无 python）；方向：G1 沙箱垫片入库+全量 510 → G2 路线 A 数据更正 → G3 selection 第三屏 → G4 Live View 拉伸 → G5 实点 → G6 收口；相对 T0 4 小时配速；附录 A–F（28 项 / 26 项 / 选择项 / 页码 / 实点法 / 指针）。**未执行**，等待用户给执行窗口/口令 |
