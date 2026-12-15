# PENTAX K-3 II 固件模拟器 · 收口 v17.1（2026-12-16 凌晨场）

> 区间：**2026-12-16 01:58 → 07:30**（本机时钟，Asia/Shanghai）。上一份收口：[v17.0](PENTAX-K3II-收口-v17.0-2026-12-15.md)（含 §10 23:17–00:59 补课）。
> 状态：**E56（E55-5 / E55-6 落地）+ E57（可选加固）完成；测试 490；e57 soak 3/3；m43 回读把 m42 两条未实测升级为实测**。
> **本轮又发生一次中断**：02:33 → 05:26（**2h53m**，原因未知）；03:00 / 04:00 / 05:00 三个整点未执行；05:26 goal round 3 回来后续完。
>
> **一句话**：把 m42 审计留下的两条代码级低危（异常入口 CPSR 掩码、EXC_TABLE 的 EXCP 键）修掉，把 E49 兜底统一进 `app.close()`，并用回读探针确认旧 SCTLR=0x00C50078 与 pabt 入口 SPSR=0x20000010。

---

## 0. 一句话结果

| 项 | 结果 |
|---|---|
| **E56**（`e56360b`，02:10:31） | ✅ E55-5/E55-6 落地：`entry_cpsr()`；pabt 入口 → **0x20000197**（A=1,I=1,F 保留；旧 0x200000D7）；SVC 入口只置 I（旧 0xC0 多置 F）；`EXC_TABLE` 改 EXCP 键（5=irq 0x3640/0x180、6=fiq 0x3754/0x1C0、7=bkpt→0x3764/0x180）；注释改 QEMU exception_index 实表 |
| **E57**（`3c8bcc4`，02:15:16） | ✅ 可选加固：`hard_exit_if_thread_alive()`（session.py）；`run_ui._close_session` 与 **`TkApp.close()`** 共用；+5 测试 |
| **m43**（`819ef5a`） | ✅ 回读探针：旧 SCTLR 实测 **0x00C50078**（确认 m42 反推）；新 0x00C5127F；pabt handler 入口 **CPSR=0x20000197 / SPSR=0x20000010 / LR=0x40** |
| 测试 | 481 → **490**（+4 `tests/test_exception_entry.py`；+5 `tests/test_exit_hardening.py`；`test_host_core2boot.py` 加断言） |
| soak | v17.1 10/10（00:53，前一场）→ **e57 3/3** → **e58 3/3** → **e59 3/3**（各 490×3；`source_dirty_runs` 空）；**E49 修复后累计 38/38 exit 0** |
| 门禁 | `verify_evening` 9 段 16 项全 OK（含新 E56 断言）；`check_all --fast` 30.6 s 四绿；doc audit 162/162/**0**；consistency 一致；`run_demo --core2-fatal` exit 0 |
| 事故 | e56 soak run 01 `test_failure`（跑动中改源码竞态，非代码错）已归档；**02:33–05:26 中断 2h53m** |

---

## 1. 时间线（本机时钟）

| 时刻 | 事件 |
|---|---|
| 01:58:54 | goal round 重新 armed（新 goal `goal-06a39ad4…`）；Get-Date 01:59:12；HEAD `11bd23f`、干净 |
| 02:0x | 读 `secondcore.py`/`core2boot.py` 掩码位置 + `%TEMP%\m42refs\qemu-helper.c`:10831–10893（UDEF/SVC→I；PABT/DABT→A|I；IRQ→A|I；FIQ→A|I|F；BKPT fall-through） |
| 02:0x | E56 改代码 + 测试：`entry_cpsr()`、`EXC_TABLE` EXCP 键+掩码、pabt `|0x180`、SVC `|0x80`、exc 表掩码、注释、`entry_cpsr`/`entry_spsr` 字段。`pytest test_exception_entry.py test_host_core2boot.py` → 25 passed 23.94 s |
| 02:10:31 | 提交 `e56360b`（E56；9 文件 +169/−30） |
| 02:11 | `verify_evening` 全过；`check_all --fast` 30.4 s 四绿；doc audit 162/162/0；consistency 一致 |
| 02:12:46 | e56 soak 启动（`--runs 3 --out _analysis/soak/e56 --label e56-postfix`；485 收集；HEAD e56360b） |
| 02:14–02:15 | E57 代码：`hard_exit_if_thread_alive()` 抽出；`run_ui._close_session` / `TkApp.close` 共用；`tests/test_exit_hardening.py` 5 条 → 490 |
| 02:15:16 | 提交 `3c8bcc4`（E57；6 文件 +122/−13） |
| 02:18:32 | e56 run 01 结束：**test_failure**（342.7 s；1 failed / 483 passed / 1 skipped）——跑动中改 run_ui.py 的竞态；02:20:03 taskkill；写 ARCHIVE；**不计入 exit 0** |
| 02:20:21 | e57 soak 起（`--runs 3 --out _analysis/soak/e57 --label e57-postfix`；HEAD 3c8bcc4；490 收集） |
| 02:26:13 / 02:32:10 | e57 run 01 ok（352.2 s）、run 02 ok（356.6 s） |
| 02:33:28 | e57 run 03 进程被终止：**会话自 02:33 起无活动（中断 2h53m）** |
| 03:00 / 04:00 / 05:00 | **整点检查未执行**（会话不存在） |
| 05:26:39 | goal round 3 回来；Get-Date 05:26:55；HEAD `3c8bcc4` |
| 05:27:20 | `--resume --runs 1 --out _analysis/soak/e57` 续 run 03（PID 23308） |
| 05:27–05:34 | 提交 `819ef5a`（m43 回读 + 记录）、`f8434d9`（verify E56 断言 + m43 结果 JSON）、`d532c6c`（e57 3/3 + e56 归档） |
| 05:33:00 | e57 **3/3 exit 0**（run 03 339.6 s） |
| 05:35–05:40 | E57 后门禁：verify_evening 全过（含 E56 断言）；check_all --fast 30.6 s 四绿；doc audit 162/162/0；consistency 一致 |
| 05:40–06:00 | 写 v17.1 收口 / 当前入口-12-16 / README / 记录 |
| 06:00:19 | **06:00 整点检查**（HEAD `f71cfc2` clean）→ 提交 `53ee74f`（记录 §4）→ e58 soak 起（06:00:31） |
| 06:17:48 | e58 **3/3 exit 0**（346.8/351.4/338.8 s）→ 提交 `7f2295d` → e59 soak 起（06:19:08） |
| 06:36:11 | e59 **3/3 exit 0**（340.4/342.5/340.2 s）→ 累计 38/38 |
| 07:00 | 07:00 整点检查 → 收尾 |
| 07:00–07:30 | 收尾门禁 + 最终提交 + 总结 |

---

## 2. 交付

### 2.1 E56（E55-5 / E55-6 落地）

- `k3ii/engine/secondcore.py`：新增 `entry_cpsr(old, mode, mask)`（`(old & ~0x1F) | (mode & 0x1F) | mask`，其它位含旧 F 保留）；
  `EXC_TABLE` 改 5 元组 + **EXCP 键**：1 undef 0x80、2 svc 0x80、3 pabt 0x180、4 dabt 0x180、**5 irq 0x3640 0x180**、**6 fiq 0x3754 0x1C0**、**7 bkpt → 0x3764 0x180**；`exc` 分支用表内掩码；SVC 分支 `entry_cpsr(old, 0x13, 0x80)`；204–205 注释改 QEMU `exception_index` 实表。
- `k3ii/host/core2boot.py`：pabt 入口 `new_cpsr = (cpsr & ~0x1F) | 0x17 | 0x180` → 从旧 0x20000010 得 **0x20000197**；assists 文案改 `CPSR=0x20000197 abort 模式（A=1,I=1,F 保留）`；`fatal_exec["entry_cpsr"]` / `svc_firmware["entry_cpsr"/"entry_spsr"]` 新字段。
- 实测：`run_demo --core2-fatal` 输出含 `CPSR=0x20000197 … SPSR=0x20000010、LR=0x40、PC=0x0C`，exit 0；fatal 仍 42 UART 写 / 2,227 条 / 0x376C。SVC firmware 首 SVC：old(SPSR)=0x600000DF → new=0x600000D3（F 保留，old 是 System 0x1F 模式）。
- 测试：`tests/test_exception_entry.py` 4 条（掩码、F 保留、EXCP 键、表掩码）；`test_host_core2boot.py` 加断言（fatal `entry_cpsr==0x20000197`；SVC 公式 + F 保留）。
- 文档：`m42_semantics_audit.md` §6 补记 + §2/§4 状态；`m31_report` §3 与 v16 §10.3 加【E56 更正】；保真度清单 §5 E55 行改「已修」。

### 2.2 E57（可选加固，exit_paths_audit §4）

- `k3ii/ui/session.py` 新增 `hard_exit_if_thread_alive(session, _exit=os._exit)`：`thread_alive_after_close` → flush + `os._exit(0)`；线程已停 → False。
- `run_ui._close_session` 改用该 helper（原先内联的同一段）；`k3ii/ui/app.py` 的 `TkApp.close()` 在 `session.close()` 后也调用（`WM_DELETE_WINDOW` 也是走 `close`）→ 补上「单用 app（不经 run_ui）」的残余口。
- `tests/test_exit_hardening.py` 5 条（helper 两个方向、app.close 走同一 helper / 走兜底不 destroy / 正常路径 destroy + 幂等、run_ui 静态接线）；`tests/test_soak_tool.py::test_exit_path_guards_still_wired` 更新为新接线。

### 2.3 m43 回读探针

- `_analysis/m43_readback_probe.py`：**不改 k3ii**——运行时把 `SC2.SecondCore` 换成子类，在 uc 上挂 `UC_HOOK_CODE` 读四个地址的寄存器；`_analysis/m43_readback_report.md` + `m43_readback_result.json`。
- 旧 SCTLR（0x020B4D2C 的 r1）= **0x00C50078** → m42 的算术反推**实测确认**；即将写入 0x00C5127F；写后 C1_C0_2 回读=0（Unicorn 不可作证）。
- pabt handler 入口（0x3764）：**CPSR=0x20000197、SPSR=0x20000010、LR=0x40** → m42 「SPSR_abt 无实测回读」**已回读**；同时实测确认 E56 掩码在 handler 生效。

### 2.4 soak / 门禁

- **e57 soak**（HEAD `3c8bcc4`，`--runs 3 --out _analysis/soak/e57 --label e57-postfix`）：run01 352.2 s / run02 356.6 s / run03 339.6 s（02:33 中断后 05:27 续完）；**3/3 ok**；每次 490 收集（489 passed / 1 skipped）；`source_dirty_runs` 空。
- **e58 / e59 soak**（06:00 后追加累积；`--out _analysis/soak/e58|e59`）：e58（06:00:31 起，HEAD 53ee74f）346.8/351.4/338.8 s（mean 345.65，total 1036.94）；e59（06:19:08 起，HEAD 7f2295d）340.4/342.5/340.2 s（mean 341.02，total 1023.06）；各 **3/3 ok**、490×3、`source_dirty_runs` 空。
- **e56 race**（归档、不计入）：run 01 `test_failure` 1 failed/483 passed/1 skipped（跑动中改 run_ui.py → 旧断言读到新文本）。
- 修复后累计：**38/38 exit 0**（12-14 的 17 + 16:xx 的 2 + v17.1 的 10 + e57/e58/e59 的 9）；另有 2 次非引擎 test_failure 归档（12-15 23:34 testbug、12-16 02:12 edit-race）。
- 门禁：`verify_evening` **9 段 16 项全 OK**（E48 段新增 E56 断言 `CPSR=0x20000197`）；`check_all --fast` **30.6 s 四绿**；`m41_doc_audit` 162 命中/162 已解释/**0 未解释**；`consistency_check` 全部一致。

---

## 3. 关键数字

| 项 | 值 |
|---|---|
| 测试 | 481 → **490**（+4 E56、+5 E57） |
| e57/e58/e59 soak | 各 3/3 ok；e57 352.2/356.6/339.6 s（mean 349.48）；e58 346.8/351.4/338.8（mean 345.65）；e59 340.4/342.5/340.2（mean 341.02）；490×3；source_dirty_runs 空 |
| 累计 | 38/38 exit 0（17+2+10+3+3+3） |
| E56 值 | pabt 0x20000197（旧 0x200000D7）；SVC 只置 I；FIQ mask 0x1C0；IRQ 0x180；FIQ 目标 0x3754 |
| m43 | 旧 SCTLR 0x00C50078；新 0x00C5127F；handler SPSR 0x20000010；CPSR 0x20000197；LR 0x40 |
| verify / check_all | 9 段 16 项全 OK；30.6 s 四绿 |
| doc audit | 162 命中 / 162 已解释 / 0 未解释 |

---

## 4. 诚实边界（接 v17.0 §5 第 23–29 条）

30. **02:33 → 05:26 中断 2h53m**（原因未知，外部）；03:00/04:00/05:00 三个整点未执行；e57 run 03 的进程被终止（无 run 记录）→ 05:27 `--resume` 续完。
31. **e56 soak run 01 的 test_failure** 是「跑动中改源码」的竞态（旧收集的 `test_exit_path_guards_still_wired` 读到了 E57 后的 run_ui.py），**不是 E56 代码错**；已归档 `_analysis/soak/e56/ARCHIVE-2026-12-16-0212-midrun-edit-race.md`、不计入 exit 0。
32. E56 的掩码依据是 QEMU v8.2.0 `helper.c:10831–10893`（+ ARM 语义）；**未在真机验证**；ARM ARM DDI0406C 原文本轮未全取到。
33. Unicorn 2.1.4 的 `C1_C0_2` 回读恒为 0 → **SCTLR bit9(R) 写入后是否存住仍未验证**（旧 SCTLR bit9=0 已回读；新值 r1=0x00C5127F 已见）。
34. e57 soak 的 3 次是 `3c8bcc4`（E57）上的；E56 后 E57 前没有独立整轮 soak（e56 的 run01 被竞态打断）→ 但 e57 的 3 次已覆盖 E56+E57 的最终代码（跑的是 `3c8bcc4`，含 E56 的改动）。
35. 12-16 的「7:30 前持续」：实际执行 = 02:00–02:33（33 min）+ 05:26–07:30（约 2h）→ 因中断只做了约 2.5h；**不是完整的 5.5h**。
36. e58/e59 是 06:00 之后追加的 soak（HEAD 53ee74f / 7f2295d）；只累积样本，没有改代码。

---

## 5. 遗留与下一步

1. **ARM ARM 原文**：QEMU/Linux 引用已足；DDI0406C 原文本轮未全取到（部分 via documentation-service）→ 可补。
2. **SCTLR bit9 存住**（Unicorn 回读=0 不可作证）；可换别的探针（如读内存/TLB 行为）或标「未知」。
3. 可选：把 m43 回读字段（旧 SCTLR、handler SPSR）并入 core2boot 结果常驻（当前是独立探针）。
4. ~~可选：e57 后再跑几轮 soak 累积~~ → ✅ e58/e59 各 3/3 → 累计 38/38。
5. 不重开：P0 / 排版 / 图标 / 触发 / 推帧 / 按键采样 / 事件消费 / 设备中断建模（已结案）；cache 时序不建模。

---

## 6. 提交与文件

- 提交：`e56360b`（E56）→ `3c8bcc4`（E57）→ `819ef5a`（m43 + 记录）→ `f8434d9`（verify E56 断言）→ `d532c6c`（e57 3/3 + e56 归档）→ 终值提交（本文件 + 入口 + README）。
- 文件：`docs/PENTAX-K3II-收口-v17.1-2026-12-16.md`（本文件）、`docs/PENTAX-K3II-当前入口-2026-12-16.md`、`docs/PENTAX-K3II-自主推进-2026-12-16.md`、`_analysis/m42_semantics_audit.md` §6、`_analysis/m43_readback_report.md`、`_analysis/m43_readback_probe.py`、`_analysis/soak/e57/soak_result.json`、`_analysis/soak/e56/ARCHIVE-2026-12-16-0212-midrun-edit-race.md`、`tests/test_exception_entry.py`、`tests/test_exit_hardening.py`。

---

## 7. 变更记录

| 日期时刻 | 版本 | 变化 |
|---|---|---|
| 2026-12-16 05:4x | v17.1（12-16 凌晨场） | 新建。E56（E55-5/E55-6 落地）、E57（可选加固）、m43 回读；测试 490；e57 soak 3/3；02:33–05:26 中断与 e56 竞态入账 |
