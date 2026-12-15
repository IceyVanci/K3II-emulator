# 真机语义审计（m42）— G4 补课：14 条逐条 verdict + E55 发现

> 时刻：2026-12-15 23:17–23:5x（本机时钟，Asia/Shanghai）｜goal round 1/256「补课」
> 分报告（完整逐条证据，本文件只汇总；先看它们再见 verdict）：
> - Part A `_analysis/m42_part_a_mmu_exc.md` — B1-2..B1-5（SCTLR / DACR-TTBR-页表拷贝 / pabt LR+4 / 异常投递）
> - Part B `_analysis/m42_part_b_svc_chain.md` — B1-6..B1-9（SVC 向量 / cache 等待循环 / User 进入 / 0x3C→0x40 链）
> - Part C `_analysis/m42_part_c_boundaries.md` — B1-10..B1-14（边界 10 / pabt handler / intno / SVC 号段 / 宿主辅助）
> - Part D `_analysis/m42_part_d_fidelity_review.md` — F1–F35 逐条复核（✅28 / ⚠️6 / ❌1）
> 方法：4 个并行子代理（g4-mmu-exc / g4-svc-chain / g4-boundaries / g4-fidelity）各写一份 part 文件；root 汇总 + 决定 E55 更正。
> 外部规范：ARM DDI0406C（Part C 取到 documentation-service 原文片段；其余 401/超时）、QEMU v8.2.0 源码、Linux v6.6 头文件、Unicorn 2.1.4 源码/微实验。
> **局限**：未在真机验证（与 E54 同口径：规范 + 参考实现 + 本地实测）；ARM ARM 原文本轮未全取到 → 部分以 QEMU/Linux 参考实现为准，【推断】处已注明。

---

## 0. 一句话

**14 条候选声明：12 条成立（已实测 / 与规范一致）、2 条有错（E55 措辞级）；另 4 条附带发现（1 条文档硬错 + 1 条表述 + 2 条代码级低危偏离）。**
没有发现改变 E54（AP=2 用户只读 / 0x3C 仅 XN 挡）或三目标结论的硬错。
`docs/PENTAX-K3II-保真度清单-2026-12-15.md` 的 F1–F35 已逐条复核：✅ 28 / ⚠️ 6（引用号，不改结论）/ ❌ 1（F17 数字，已改）。

---

## 1. 逐条 verdict（14 条）

| # | 声明（简） | verdict | 关键复核结论 / 依据 |
|---|---|---|---|
| **B1-1** | AP / XN / domain / DACR 语义（E54） | 已实测+与规范一致（复核） | 0x912→AP2/dom8/XN1、0x902 仅清 XN、0x502 AP1、0x012 dom0 manager；DACR 0x5555FFFF（dom0–7 manager）；m41 合成 48 格 + 真核 5 变体；Part D 位级再算一致 |
| **B1-2** | `SCTLR=0x00C5127F` 的位含义 | 已实测+与规范一致 | QEMU v8.2.0 cpu.h:1322–1383 逐位：M0=1、A1=1、C2=1、CP15BEN5=1、I12=1、V13=0、Z11=0、WXN19=0、EE25=0、TE30=0；m27b 印的 6 位对但不全；旧值 0x00C50078 为反推；bit9(R) 存储未验；m31c 的 UC 回读=0 不可作证 |
| **B1-3** | 第二核写 DACR=0x5555FFFF、TTBR=0x40000000、页表 16 KiB 拷贝 | 已实测+与规范一致 | 0x02021014 ldr → 字面量 0x020214F8=0x40000000 → bl 0x020B4CD0 → mcr c2,c0,0；0x02020FF8 源 0x020214F4=0x020CC000，r2=0x1000 → 4096 字=16 KiB → 目标 0x40000000；16 条 OR 复算 = 0x5555FFFF；L1 值与 m31c 实测一致 |
| **B1-4** | prefetch abort 的 LR = 故障地址 + 4 | 已实测+与规范一致 | QEMU helper.c:10850–59 `offset=4`（dabt=8）、10690 `LR=PC+offset`；0x3C 取指失败 → LR=0x40；0x3764 `mov r0,lr` → 0x0100F7F8 → 0x020B5278 → 串 0x020B5320；实测 `PC-00000040` 打的是 LR |
| **B1-5** | 异常投递：mode 0x17、SPSR=旧 CPSR、LR=pc+4、PC=0x0C、0x0C→0x3764 | 已实测+与规范一致 | 向量表：0x0C=`ldr pc,[pc,#0x18]`→0x2C 字面量 0x3764（**不是「0x0C 处存 0x3764」**）；mode 0x17、LR=0x40、PC=0x0C、轨迹 0x0c→0x3764→0x3768→0x0100F7F8→… 与 m31b/m31i 一致；SPSR 无实测回读（代码核对） |
| **B1-6** | SVC 向量路径：`svc_entry="lr_pc"` 的 LR=pc、SPSR、SVC 模式；0x08→0x377C；`movs pc,lr` 返回 | 已实测+与规范一致 | 0x08 `ldr pc,[pc,#0x18]` → 0x28 → 0x377C；0x377C 读 SPSR、tst #0x20、`ldr [lr,#-4]` 取号；Unicorn 微实验：INTR 回调时 PC=下一条；`movs pc,lr` 按 SPSR 恢复；m34 vector：1104 次 SVC 全经 0x377C、9/9 里程碑 |
| **B1-7** | cache 等待循环 0x381C/0x3834：跳过 + 置 Z=1 等价「已完成」；分派语义等价、时序不等价 | 已实测+与规范一致（推断已标） | 0x381C = `mrc p15,0,apsr_nzcv,c7,c10,3` + `bne 0x381C`（test-and-clean，QEMU TC_DCACHE，bit30→Z），0x3834 为 c7,c14,3（TCI）；= SVC 9 / SVC 0xA 的 handler；Unicorn 2.1.4 该 MRC `UC_ERR_INSN_INVALID` → on_invalid PC+=4 → Z 不变 → bne 死循环；assist 置 Z + PC+=4 → 0x3824 起照跑；**时序不等价**（边界 14） |
| **B1-8** | User 模式进入：`0x020B5158 subs pc,lr,#4` 使 CPSR=0x20000010 | **有错（E55-3，措辞）** | 反汇编 `E25EF004 subs pc,lr,#4`；该指令从 SPSR（=0x00000010）恢复 CPSR → **直接结果 0x00000010**（User/ARM）；60k trace：59312→0x10，59323→0x40000010，59328→0x60000010，**59334→0x20000010**（C 由后续比较置 1）；418,334 时 0x20000010 仍一致 |
| **B1-9** | 0x3C/0x40 路径：thunk 0x0100F3A8 → `b 0x3C` → `b 0x40` → 代码 SRAM | 已实测+与规范一致（E55-4 措辞） | 0x0100F3A8 = `b 0x3C`；0x3C=`push {r4,r5,r6,lr}`；**0x40 不是分支**，是 0x3C `push` 后顺序的 `bl 0x0100F564` → `b 0x02027464` → `bx lr` → 0x44；0x40 = 0x3C+4 由 pabt LR offset=4 解释 |
| **B1-10** | 真机 MMU 开后向量区 XN=1 ⇒ 任何异常双重故障锁死（边界 10） | 与规范一致（真机未复现） | 0x00C5127F → M=1、V=0（低向量）；L1[0]=0x912 → AP2/XN1/dom8=client；向量 0x04–0x1C 全在低 1MB → 取向量 permission fault → pabt 向量 0x0C 又 fault → **pabt 自循环**（ARMv7-A 无 “double fault” 异常，只能 reset）；E54 后仍成立 |
| **B1-11** | 固件 pabt 处理器「打印 + b .」不恢复 | 已实测 | m31i：42 次 UART 写 = `C Core Prefech Abort before PC-00000040!
`（42 半字）；2,227 条；末 PC 0x376C `feffffea b .`；0x3764 `mov r0,lr` → `bl 0x0100F7F8` → 0x020B5278；m31g 不补 UART ready 卡 0x020275B4 |
| **B1-12** | Unicorn `intno` 是 ARM 异常向量号：1=undef,2=svc,3=pabt,4=dabt,6=irq,7=fiq | **有错（E55-6）** | intno 是 Unicorn/QEMU 的 `exception_index`（EXCP_*）：实测 svc#5→2、bkpt→7、smc→13；源码枚举 5=IRQ、6=FIQ、7=BKPT（注释把 6/7 标反）；`1=UDEF` 在装了 UC_HOOK_INSN_INVALID 的路径走 INVALID 钩子不入 INTR；`EXC_TABLE` 的 `6:("irq",…)` 同错、缺 5 条目（只有 `svc_entry="exc"` 会踩）；当前 2=SVC / 3=pabt 正确 |
| **B1-13** | SVC 号段：A9 4..0x1B（0..3 致命）；C-Core 0..5 / 6..0x10 | 已实测 | 静态反汇编：A9 `cmp ip,#4`→blt、`cmp ip,#0x1b`→bgt 皆 0x022EC2F4（panic）；C-Core 0x020D8B98（→ITCM 0x377C）`subs r1,r1,#6`→0x38F8；`cmp r1,#0xa` + 表 0x37AC 11 项；与 m33 逐条一致 |
| **B1-14** | 宿主辅助清单：E48 清 XN + UART ready；E52 清 XN + c7 完成；`--core2-diag` 跳 SCTLR；SVC 直投 | 已实测 | 逐项在 core2boot.py 有代码：`e0 & ~0x10`、`0x3008005D<-0x04`、CPSR 0x17|0xC0、CPSR/SPSR/LR/PC；WAIT_LOOPS 置 Z；diag 0x020B4D44→PC=+4；intno==2→LR=pc→PC=0x020B4EC4；与 F1–F5 一致，无漏列 |

计数：14 条 = 12 成立（已实测 / 与规范一致）+ 2 有错（B1-8、B1-12）。

---

## 2. E55 发现与处置（6 条）

| 编号 | 发现 | 级别 | 处置 |
|---|---|---|---|
| **E55-1** | F17 四封装指令数 33/46/33/35=147（m22 在 epilogue 前截断）→ **36/47/34/36=153** | 文档数字 | ✅ 已改：保真度清单 F17；`m22_layout_report.md` 顶部【E55 更正】+ 5 处行内注；`m42_e55_wrapper_recount.py`（可复跑，capstone assert 153） |
| **E55-2** | `m25_core1_report` §7.1 向量表整表错位（0x00→0x3758、0x08→0x3764、0x0C→0x3770、0x10→0x3640、0x18→0x3754）→ 实为 0x00→0x02000000；0x04→0x3758；0x08→0x377C；0x0C→0x3764；0x10→0x3770；0x18→0x3640；0x1C→0x3754 | 文档硬错 | ✅ 已在 §7.1 加【E55 更正】块 |
| **E55-3** | plan B1-8「subs pc,lr,#4 使 CPSR=0x20000010」→ 直接结果 **0x00000010**（SPSR=0x10）；第 59334 条起 C=1 → 0x20000010（418,334 一致） | 文档措辞 | ✅ 已改 plan 行 + E55 注（60k trace 在 Part B） |
| **E55-4** | plan B1-9「b 0x40」→ 0x40 是 0x3C push 后顺序的 `bl 0x0100F564`；「0x0C 处的字是 0x3764」→ 0x0C 是 `ldr pc,[pc,#0x18]`，0x2C 字面量=0x3764 | 文档措辞 | ✅ 已改 plan 行 + E55 注 |
| **E55-5** | 异常入口 CPSR 掩码 A/F 位：`core2boot.py:275` 的 pabt 给 `0x200000D7`（F=1,A=0）；QEMU v8.2.0（helper.c:10850-59,10633-49）应为 A=1,I=1,F 保留 → `0x20000197`；`secondcore.py:261` 的 SVC 入口 `|0xC0` 多置 F（应 0x80）；`secondcore.py:215` 同型 | 代码，低危 | ✅ **2026-12-16 02:xx 已修**（`entry_cpsr()`；pabt → 0x20000197）— 见 §6 |
| **E55-6** | `intno` 注释/`EXC_TABLE`：写「ARM 异常向量号 1=undef,2=svc,3=pabt,4=dabt,6=irq,7=fiq」；实为 Unicorn/QEMU `exception_index`（EXCP）：2=SVC、3=pabt、5=IRQ、6=FIQ、7=BKPT、13=SMC（实测）；1=UDEF 走 INSN_INVALID 不入 INTR；`EXC_TABLE` 的 `6:("irq")` 同错、缺 5 | 代码注释/潜伏表 | ✅ **2026-12-16 02:xx 已修**（EXCP 键：5=irq / 6=fiq / 7=bkpt）— 见 §6 |

**非 E55 的措辞**：边界 10 的「双重故障」是俗称——ARMv7-A 无该异常，实为 pabt 向量取指 permission fault → pabt 自循环（只能 reset）；v16 §10.5「打印 + b . 只在 MMU 关成立」宜限定「固件原样页表（未清 XN）下」（E48 清 XN 后 MMU 仍开、handler 确实执行）。

---

## 3. F1–F35 保真度清单逐条复核（Part D）

- 结果：**依据对得上 ✅ 28 / ⚠️ 6（引用号）/ ❌ 1（F17 数字）**；verdict：已实测+与规范一致 10、已实测 22、推断 2、有错 1。
- 已修：F17 数字（E55-1）；F6 依据（E51 + v16 §12.6 + atlas §1）；F16 补 v16 §11/session.py/run_ui.py；F26 补 缺失项总表 E2；F27 依据改 v17 §2.2/§11 + cpu.py；F30 条号改 §5 第 2 条；F33 加 16:45 时点。
- 逐条 verdict 见 `_analysis/m42_part_d_fidelity_review.md` 主表（35 行）；保真度清单已回填「复核」列与 §5。
- 旁证：`m25_core1_report` §7.1 向量表错位（E55-2，已改）；atlas 报告 `7547c12c…` 是磁盘 zlib 段 sha，「payload sha256」字段同名异义（header 的 payload_sha256=189a1151… 为解压后 3,329,582 B）——不影响 41,824 B / 721 条 / 入库结论。

---

## 4. 未验证 / 遗留

1. ~~**E55-5 代码掩码**~~ → ✅ **2026-12-16 02:xx 已修**（见 §6）：pabt → 0x20000197；SVC → 只置 I；exc 按 EXC 表掩码；测试 +4。
2. ~~**E55-6 intno 注释/EXC_TABLE**~~ → ✅ **2026-12-16 02:xx 已修**（见 §6）：注释改 EXCP 实表；EXC_TABLE 5=irq/6=fiq/7=bkpt。
3. ~~SPSR_abt 写入值无实测回读~~ → ✅ **2026-12-16 02:2x m43 回读 0x20000010**（0x3764 handler 入口）；见 §6 末 + `_analysis/m43_readback_report.md`。
4. ~~旧 SCTLR 值（0x00C50078）为算术反推~~ → ✅ **2026-12-16 02:2x m43 实测回读 0x00C50078**（0x020B4D2C r1）；**SCTLR bit9(R) 是否存住仍未验**（C1_C0_2 回读恒 0，不可作证）。
5. ARM ARM DDI0406C 原文未全取到（web_search 401 / 超时）；规范依据以 QEMU v8.2.0 + Linux v6.6 + Unicorn 2.1.4 为准。
6. 未在真机验证；B1-10 为规范推导。未复跑 m33/m34/m24 大实验（只重读已存 result JSON + 静态反汇编；新跑 60k trace 1.4 s + <1 s Unicorn 微实验）。
7. `m27c` 列出的其它 TTBR 写点未逐条反汇编（不在第二核路径）。

---

## 5. 复现入口

- 4 份 part 文件（`_analysis/m42_part_{a,b,c,d}_*.md`）各自含复现命令与外部规范 URL。
- 重数 E55-1：`& $PY _analysis/m42_e55_wrapper_recount.py` → W0 36 / W1 47 / W2 34 / W3 36 / TOTAL 153。
- 证据回执：`m31b_result.json`（vector_table）、`m31i_result.json`（fault pc=60/cpsr=0x20000010/LR=0x40/final_pc=0x376C/uart 42）、`m31d_result.json`、`m34_result.json`、`m41_report.md`。

---

## 6. 补记（2026-12-16 02:xx）：E55-5 / E55-6 已落地（E56）

> 触发：2026-12-16 01:58 goal round 重新 armed → 02:00 起续场；首项就是把 §4 的两条代码级遗留修掉。

- `k3ii/engine/secondcore.py`：
  - 新增 `entry_cpsr(old, mode, mask)`：`(old & ~0x1F) | (mode & 0x1F) | mask`（其它位含旧 F 原样保留）；
  - `EXC_TABLE` 改 5 元组 + **EXCP 键**：1 undef(0x80)、2 svc(0x80)、3 pabt(0x180)、4 dabt(0x180)、5 **irq** 0x3640(0x180)、6 **fiq** 0x3754(0x1C0)、7 **bkpt** → pabt 0x3764(0x180)（QEMU v8.2.0 helper.c:10831–10893 对照）；
  - `exc` 分支用表内掩码（旧 `|0xC0`）；SVC 分支 `entry_cpsr(old, 0x13, 0x80)`（旧 `|0xC0`）；
  - 204–205 注释改为 QEMU `exception_index` 实表（1=UDEF 走 INSN_INVALID、2=SWI、3=PREFETCH_ABORT、4=DATA_ABORT、5=IRQ、6=FIQ、7=BKPT、13=SMC）。
- `k3ii/host/core2boot.py`：pabt 入口 `new_cpsr = (cpsr & ~0x1F) | 0x17 | 0x180` → 从旧 0x20000010 得 **0x20000197**；assists 文案 `CPSR=0x20000197 abort 模式（A=1,I=1,F 保留）`；`fatal_exec["entry_cpsr"]` 新字段；`svc_firmware["entry_cpsr"/"entry_spsr"]` 新字段（首个 SVC 实测 old=0x600000DF → new=0x600000D3，F 保留）。
- 测试：`tests/test_exception_entry.py` **+4**（→ **485** 收集）；`test_host_core2boot.py` 加断言（fatal `entry_cpsr==0x20000197` / assists 文本；SVC 公式 + F 保留）。
- 实测回执：`run_demo --core2-fatal` 输出 `CPSR=0x20000197 abort 模式（A=1,I=1,F 保留）、SPSR=0x20000010、LR=0x40、PC=0x0C`；exit 0；fatal 仍 42 UART 写 / 2,227 条 / 0x376C。`pytest tests/test_exception_entry.py tests/test_host_core2boot.py` → **25 passed in 23.94s**。
- 旧数字更正：`m31_report` §3 与 v16 §10.3 的 0x200000D7 均加【E56 更正】；保真度清单 §5 的 E55 行改「已修」。
- **m43 回读确认（2026-12-16 02:2x）**：`_analysis/m43_readback_probe.py` → 旧 SCTLR 实测 **0x00C50078**（§4-4 反推确认）；pabt handler 入口（0x3764）**SPSR=0x20000010、CPSR=0x20000197、LR=0x40**（§4-3 已回读；E56 掩码在 handler 生效）。见 `_analysis/m43_readback_report.md`。
