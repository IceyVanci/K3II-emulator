# m42 part C — 边界 10–14：向量区 XN 锁死、致命处理器、intno、SVC 号段、宿主辅助

> 审计人：g4-boundaries（子代理，G4 语义审计补课 Part C） ｜ 时刻：2026-12-15 23:54:36 +08:00（`Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'` 现算） ｜ 只读复核；除本文件外未改任何代码/文档/镜像
> 范围：v17.0 计划 B1 表第 10–14 条（`docs/PENTAX-K3II-自主长程计划-v17.0-2026-12-15.md`:174–178）。未跑全量 pytest / 重仿真（后台 soak 在跑）；只做轻量 Unicorn 合成校准（<1 s）、镜像静态反汇编、读规范/Unicorn 源码、重读报告。
> 本文件写入路径：`F:\gfx100s-emulator\pentax\_analysis\m42_part_c_boundaries.md`。

## 结论摘要

**5 条中 4 条成立，1 条有错（E55 候选）：B1-12 的 `intno` 映射。**
- B1-10：**与规范一致**（逐规则推导：MMU 开 + SCTLR.V=0 + L1[0] XN=1/dom8 client → 取任何向量都 permission fault → 再取 pabt 向量 0x0C 再 fault → 无限自循环；不是真机实测）。
- B1-11：**已实测**（m31i 打印 42 个半字 = `C Core Prefech Abort before PC-00000040!\r\n`，之后 0x376C `b .`；2,227 条）。
- B1-12：**有错（E55 候选）** —— `intno` 是 Unicorn 的 QEMU `exception_index`（`EXCP_*`），**不是**“ARM 异常向量号”；`6=IRQ, 7=FIQ` 标反（实际 5=EXCP_IRQ、6=EXCP_FIQ、7=EXCP_BKPT，且 bkpt=7 已被 m3 校准实测）；`1=Undef` 在本项目装了 `UC_HOOK_INSN_INVALID` 的情况下不会走 INTR。实际在用的 2=SVC / 3=PrefetchAbort 正确。
- B1-13：**已实测**（静态反汇编本次独立复核 + 旧运行报告：A9 4..0x1B 分派、<4/>0x1B 落 0x022EC2F4 panic；C-Core 0..5 与 6..0x10 两支）。
- B1-14：**已实测**（E48/E52/--core2-diag/SVC 直投 4 类宿主辅助逐项在 `core2boot.py` 有代码；与保真度清单 F1–F5 一致，无遗漏、无多列）。
- 冲突扫描：v16 §15.6 边界 9–15、v17 §5 边界 16–22 与本次结论**无硬冲突**；仅 v16 §10.5 一句“「打印 + b .」只在 MMU 关（早启动阶段）成立”在 E48 自身（清 XN 后 MMU 仍开、处理器确实执行并打印）面前需要加“固件原样权限下”的限定（措辞问题，非 E55）。

## 逐条 verdict

| # | 声明（旧文出处） | 现在依据（文件:行 / 报告节） | 独立复核动作与结果 | verdict | 备注 |
|---|---|---|---|---|---|
| **B1-10** | 真机 MMU 开后向量区 XN=1 ⇒ 任何异常双重故障锁死（边界 10）（v17 计划:174；v16 §10.5:232–242、§15.6 第 10 条:500；m31_report:73–78；F4/F34） | `m41_report.md`:30–43,77–86,94–108；v16 §16:546；`core2boot.py`:48–55；ARM DDI0406C：XN / 向量表 / Prefetch Abort 三节 | 重算位：0x00C5127F: bit0=1(M)、bit13=0(V)；L1[0]=0x912 → AP=2、XN=1、dom=8，DACR=0x5555FFFF → dom8=client（1）；向量 0x04..0x1C 全在低 1MB；按 ARM ARM 的 XN/异常入口/向量表规则推导出 pabt 自循环。详见 §B1-10 | **与规范一致** | 真机未复现（v17:105 已声明）；ARMv7-A 无“double fault”这条异常，准确说是无限 pabt 自循环、只能 reset 退出 |
| **B1-11** | 固件 pabt 处理器「打印 + b .」不会恢复；核对 0x376C 与 E46/E47/E48 口径（v17:175；m31_report §3–§5；v16 §10.3–10.5） | `_analysis/m31i_out.txt`（`fault={'pc': 60, 'cpsr': 536870928 ...}` / 42 写 / 末 pc 0x376C）；`m31_report.md`:45–58；`core2boot.py`:186–235,334–362；v16 §10.4:221–227 | 重读 m31i 实测输出：路径 0x0C→0x3764→0x3768→0x0100F7F8→0x020B5278→…；0x3764 `mov r0,lr`（打印 LR=0x40）、`bl 0x100f7f8`；0x376C `feffffea b #0x376c`（自环）；UART 42 次 @0x30080054；post-fault 2227 条；m31g 不补 UART ready 只写 1 个字符即卡 0x020275B4。详见 §B1-11 | **已实测** | E46 的 `Fatal Error` 文案/错位已被 E48 推翻；E47 是“会打印”+ 文案，E48 才执行了它 |
| **B1-12** | Unicorn `intno` 是 ARM 异常向量号：1=undef, 2=svc, 3=pabt, 4=dabt, 6=irq, 7=fiq（`secondcore.py`:204–205；v17:176） | Unicorn 2.1.4 `qemu/target/arm/cpu.h`:32–43；`qemu/accel/tcg/cpu-exec.c`:412；`qemu/target/arm/unicorn_arm.c`:574–586,781；`secondcore.py`:60–68,157–160,307–309；m3 校准记录 2026-12-05:5252–5271,5403 | 本次轻量 Unicorn 实测：`svc#5`→intr=[2]；`udf`+INV→intr=[]、invalid=[0x100000]、UC_ERR_INSN_INVALID；`udf` 无 INV→intr=[]；`bkpt`→[7,7]；`smc`→[13]。源码：cpu-exec.c:412 传的是 `cpu->exception_index`（EXCP 枚举）；6 是 EXCP_FIQ 不是 IRQ、7 是 EXCP_BKPT 不是 FIQ。详见 §B1-12 | **有错（E55 候选）** | 在用的 2/3 正确；错的是命名（EXCP 不是“向量号”）与 6/7 两个标号；`EXC_TABLE` 的 `6:("irq",…,0x3640)` 是潜伏错 |
| **B1-13** | A9 侧 SVC 号段 4..0x1B（0..3 致命转储）；C-Core 号段 0..5 / 6..0x10（v17:177；m33_report:24–32；snippet_s78:94,97；a1a_report:76；m24_report:414） | 本次静态反汇编 `p0_image.bin` @0x022EC204 段与 0x020D8B98（→ITCM 0x377C）；`a1a_report.md`:72,186；`P4a-syscall-80044D00.md`:88–90；m33_report:19–38 | 独立反汇编：A9 `cmp ip,#4`(0x022EC224) → `blt 0x022EC2F4`；`cmp ip,#0x1b`(0x022EC22C) → `bgt 0x022EC2F4`；`b 0x022EC2A8`。C-Core：`subs r1,r1,#6` → `bmi 0x20D8D14`（=ITCM 0x38F8）；`cmp r1,#0xa` + `ldrls pc,[pc,r1,lsl#2]` + 表 0x37D8..0x38E4（11 项）。详见 §B1-13 | **已实测** | 没有重跑模拟器；静态字节与 m33 报告的运行时反汇编逐条一致 |
| **B1-14** | 宿主辅助清单：E48 清 XN + UART ready；E52 清 XN + c7 完成；`--core2-diag` 跳过 SCTLR；SVC 直投（v17:178；F1–F5:15–19） | `core2boot.py`:215–218,236–251,257–289,291–306；v16 §15.6:499–505；m31_report:56–58；m34_report:12–30；m41_report:125–131；F1–F5 | 逐项读代码核对：① E48：`e0 & ~0x10` @0x40000000、`0x3008005D<-0x04`（on_code 每轮再补）、投递 CPSR=0x17+0xC0/SPSR/LR=pc+4/PC=0x0C；② E52：清 XN + 0x381C/0x3834 跳过并置 Z=1；③ diag：0x020B4D44 直接改 PC 到 0x020B4D48；④ 直投：intno==2 → CPSR=SVC 模式、LR=pc（已越过 SVC）、PC=0x020B4EC4。与 F1–F5 一致，无漏列。详见 §B1-14 | **已实测** | `core2boot.py`:181 仍写死 `svc_entry="lr_pc"`（直投为默认）；F1“两处宿主辅助”另加“按 ARM 语义投递”本身是硬件建模，不算辅助 |

---

## 详细证据

### B1-10 — 真机 MMU 开后向量区 XN=1 → 异常取向量又 fault → 无限 pabt（边界 10）

**声明/出处**：v17 计划:174（B1-10）；v16 §10.5:232–242；v16 §15.6 第 10 条:500；m31_report:73–78；保真度清单 F4/F34。E54 已确认“边界 10 仍成立”（m41_report:128–129；v16 §16:546）。

**逐步复核（全部从现成事实 + ARM ARM 原文推导，未改代码）：**
1. **MMU 开 + 低向量**：SCTLR=0x00C5127F（m27a，见 m31_report:43–54；core2boot:48–49）。`0x00C5127F & 1 = 1` → M=1（ARM ARM SCTLR：`M, bit[0] — MMU enable`）；`(0x00C5127F >> 13) & 1 = 0` → V=0（ARM ARM SCTLR：`V, bit[13] — 0 Low exception vectors, base address 0x00000000`）。所以异常基址=0。
2. **低 1MB 的权限**：`L1[0]=0x00000912`（m41_report:101）。算位：`AP=(0x912>>10)&3=2`（URO_SRW 用户只读/特权读写）；`XN=(0x912>>4)&1=1`；`domain=(0x912>>5)&0xF=8`。DACR=0x5555FFFF：`(0x5555FFFF>>16)&3=0x5555&3=1`=client（m41_report:94–95；`core2boot.py`:65–75）。
3. **向量都在低 1MB**：ARM ARM Table 10.3 / “Exception vectors and the exception base address”：offset 0x04 Undefined、0x08 SVC、0x0C Prefetch Abort、0x10 Data Abort、0x18 IRQ、0x1C FIQ（0x00 Reset）。0x04..0x1C 全 ∈ [0,0xFFFFF]，即全部落在 XN=1 + dom8(client) 的 L1[0] 范围。
4. **XN 的效力**：ARM ARM “Execute-never restrictions on instruction fetching”：`When the XN bit is 1, a Permission fault is generated if the processor attempts to execute an instruction fetched from the corresponding memory region.` 且 short-descriptor 下“the fault is generated only if the access is to memory in the Client domain”；`When using the Short-descriptor translation table format, the XN attribute is not checked for domains marked as Manager`。dom8=client → 检查生效；AP=2 的读权限放行、**唯一失败点是 XN=1**（与 m41 的 0x912→pabt、0x902→可执行、0xD12→pabt 实测一致，m41_report:77–86）。
5. **取向量 fault → 又进 pabt**：ARM ARM “Overview of exception entry”：`The PC is loaded from the appropriate exception vector ... Execution continues from the address held in the PC.`；Prefetch Abort 的定义：`A Prefetch Abort exception can be generated by: A synchronous memory abort on an instruction fetch.`。故第 1 次异常进入时，取它的向量（如 SVC 的 0x08）就因 XN=1 permission fault → 触发 Prefetch Abort → 该异常向量是 0x0C（也在 XN 区）→ 取 0x0C 又 fault → 又是 Prefetch Abort …… TakePrefetchAbortException 伪码：`vect_offset = 12; … SPSR[]=new_spsr_value; R[14]=new_lr_value; … BranchTo(ExcVectorBase() + vect_offset);`（每次重新进入都会覆盖 banked LR_abt/SPSR_abt）。
6. **结论**：没有任何 handler 指令能退休（PC 永远在取向量阶段 fault），循环不会自行退出，只能 reset。**“双重故障锁死”是行为概括**：ARMv7-A 没有名为 double fault 的异常；准确说是“异常取向量时的 permission fault 再触发 pabt，pabt 向量仍 XN ⇒ pabt 自循环”。边界 10 成立；真机未复现，按规范读法。

**规范出处（可复核）**：ARM DDI0406C（documentation-service，`?lang=en&rev=c`）：
- XN：`https://documentation-service.arm.com/documentation/ddi0406/c/System-Level-Architecture/Virtual-Memory-System-Architecture--VMSA-/Memory-access-control/Execute-never-restrictions-on-instruction-fetching?lang=en&rev=c`
- 向量表 / 基址：`…/Exception-handling/Exception-vectors-and-the-exception-base-address`；异常入口：`…/Exception-handling/Overview-of-exception-entry`
- Prefetch Abort：`…/Exception-descriptions/Prefetch-Abort-exception`；SCTLR：`…/SCTLR--System-Control-Register--VMSA`

### B1-11 — pabt 处理器「打印 + b .」不会恢复

**重读的实测输出**（`_analysis/m31i_out.txt`，同一份也见 m31_report §3:45–54）：`fault={'pc': 60, 'cpsr': 536870928, ...}`（=0x3C / 0x20000010 User）；`post-fault 指令数=2227 停因=count 循环点=0x0000376C`；前 40 个 PC 开头 `['0xc', '0x3764', '0x3768', '0x100f7f8', '0x20b5278', '0x20b527c', '0x20b5280', …]`；`UART 半字写 42 次`（地址 0x30080054=805830740）；还原文本 `'C Core Prefech Abort before PC-00000040!..'`；`final pc=0x0000376C cpsr=0x600000D7`。

**反汇编（同文件输出）**：`0x00003764  0e00a0e1 mov r0, lr` → `0x00003768  223040eb bl #0x100f7f8` → `0x0000376C  feffffea b #0x376c`；`0x00003770` 起是 dabt 处理器同样的 `mov r0,lr; bl 0x100f7fc; b 0x3778`。`0x0100F7F8: 9e9642ea b #0x20b5278`；`0x020B5278` 取格式串 0x020B5320 调 0x02027610（格式化）→ 0x020275C8 / 0x020275A0 逐字符写 USIO（m31_report:49–51）。`0x376C` 的 `0xEAFFFFFE` 就是 `b .`（自环）；m31i 的 `停因=count`/`final pc=0x376C` 为命令预算跑满时它还在该循环内，不是恢复。

**E46/E47/E48 口径**：E46（v16:39）说的 `...Fatal Error... before PC-%08X!`、文案与向量错位、打印故障地址，均已被 E48 推翻（v16 §10.4:221–227；m31_report:60–68）：真实串是 `C Core Prefech Abort before PC-%08X!`（`Prefech` 为固件拼写），无错位（undef→0x3758、pabt→0x3764、dabt→0x3770），打印值 = LR = 故障地址+4 = 0x40。E47 只是严格模式把“文案 + 会打印”写进报告（未执行）；E48 才把处理器真的执行了（m31i）。

**旁证（UART ready assist 必要）**：`m31g_out.txt`（不补 ready）只有 1 次 UART 写（`C`）、停在 `0x020275B4`。故 E48 的「清 XN + 补 0x3008005D=0x04」两处辅助都与报告一致（`core2boot.py`:219–226,272–274）。

**附**：`C Core Prefech Abort before PC-00000040!` 长 40 字符 + CRLF = 42，与 42 次半字写一致（本次算过）。

### B1-12 — Unicorn `intno` 到底是什么（E55 候选）

**旧说（`k3ii/engine/secondcore.py`:204–205）**：`unicorn 的 intno 是 **ARM 异常向量号**，不是 SVC 立即数：1=Undef 2=SVC 3=PrefetchAbort 4=DataAbort 6=IRQ 7=FIQ`。v17:176 把它列为待审 B1-12。

**源码/版本证据（本机 Unicorn 2.1.4，`pip show unicorn` / `unicorn.__version__`）**：
- `https://cdn.jsdelivr.net/gh/unicorn-engine/unicorn@2.1.4/qemu/target/arm/cpu.h` :32–43：`EXCP_UDEF 1` / `EXCP_SWI 2` / `EXCP_PREFETCH_ABORT 3` / `EXCP_DATA_ABORT 4` / `EXCP_IRQ 5` / `EXCP_FIQ 6` / `EXCP_BKPT 7` / `EXCP_SMC 13`。→ **5=IRQ、6=FIQ、7=BKPT、13=SMC**。
- `…/qemu/accel/tcg/cpu-exec.c`:408–413：`HOOK_FOREACH(uc, hook, UC_HOOK_INTR) { … callback(uc, cpu->exception_index, …) }` → `intno` 就是 `cpu->exception_index`，即上列 QEMU `EXCP_*` 枚举，不是“ARM 异常向量号”。
- `…/qemu/target/arm/unicorn_arm.c`:574–586 与 781：`uc->stop_interrupt = arm_stop_interrupt;`，其中 `case EXCP_UDEF: case EXCP_YIELD: return true;`。→ `EXCP_UDEF=1` 会走 `UC_HOOK_INSN_INVALID` 分支（cpu-exec.c:344–365），不是 `UC_HOOK_INTR`。`secondcore.py`:157–160,307 装了 `UC_HOOK_INSN_INVALID` 的 `on_invalid`（跳过 +4）。

**本次独立轻量实测（Unicorn 2.1.4，合成 4 条指令，<1 s）**：`svc#5` → `intr=[2]`；`udf` 且装 INSN_INVALID 钩子 → `intr=[] invalid=[0x100000] err=Invalid instruction (UC_ERR_INSN_INVALID)`；`udf` 不装钩子 → `intr=[]`、同样 UC_ERR_INSN_INVALID；`bkpt` → `intr=[7,7]`；`smc` → `intr=[13]`。
→ 逐条判：**2=SVC、3=PrefetchAbort 成立**（m3_a1 校准：svc#0/#5 都 2；项目里 intno=3 在 0x3C 实测，m31i/m41）。**6=IRQ、7=FIQ 错**：6=EXCP_FIQ、7=EXCP_BKPT（bkpt=7 已实测）、5=EXCP_IRQ。**1=Undef 在本项目不会经 INTR 看到**（`arm_stop_interrupt` 把它导到 INSN_INVALID；旧 m3_a3 也测到 udf 不报 intr）。**“intno 是 ARM 异常向量号”这个命名错**：它是 QEMU exception_index，只有 1..4 恰好与向量序号/偏移对齐。

**旁证（旧记录其实写对了一半）**：`docs/PENTAX-K3II-自主推进记录-2026-12-05.md`:5252–5271 明说“`intno` **不是** ARM 异常向量号，是 unicorn 内部异常索引；只有 `intno==2` 被证实等于 SVC”；:5403 记“实测 svc=2 / bkpt=7 / smc=13（QEMU 语义），废掉「ARM 向量号」的错误假设”。后来 12-05 的“重要更正”注释又把名称改回“ARM 异常向量号”，并加了未验证的 6/7。

**错误影响（潜在，不是当前路径）**：`secondcore.py`:62–68 `EXC_TABLE` 以 intno 为 key：`1 undef→0x3758 / 2 svc→… / 3 pabt→0x3764 / 4 dabt→0x3770 / 6 ("irq")→0x3640`。按真实 EXCP：6 是 FIQ（不是 IRQ），5=IRQ 没有条目，7=BKPT 也没条目；`svc_entry="exc"` 一旦启用，IRQ 会不匹配（落 fallback），FIQ 被当成“irq”投到 0x3640。当前默认/固件向量两路只用 intno==2 与 3（`core2boot.py`:299–306 只对 2 改 PC；`secondcore.py`:229 只对 2 投分派），所以**不影响已实测结论**。

**建议（不在本文件改代码）**：① 把 secondcore.py:204–205 的映射改为 `EXCP_*` 实表：1=UDEF（走 INSN_INVALID 钩子，不经 INTR）、2=SWI/SVC、3=PREFETCH_ABORT、4=DATA_ABORT、5=IRQ、6=FIQ、7=BKPT、13=SMC；删除“ARM 异常向量号”说法，写“QEMU exception_index”。② 修 `EXC_TABLE` 的 `6:("irq",…)`：要么 `5:("irq",0x12,0x3640,4), 6:("fiq",…)`（补正确目标地址并实测），要么标注 `svc_entry="exc"` 仅验证过 2/3、其余条目未验证。③ 可加一条小测试：装 INSN_INVALID 后 udf 不进 INTR；bkpt→7、smc→13。

### B1-13 — SVC 号段（A9 4..0x1B / 0..3 致命；C-Core 0..5 / 6..0x10）

**A9 侧（本次静态反汇编 `_analysis/p0_image.bin`，基址 0x02000000）**：
- `0x022EC204 push {r3, ip, lr}` → `mrs ip, spsr` → 取号（ldrh/ldr + bic → `ip`）→ `0x022EC224 cmp ip,#4` → `0x022EC228 blt 0x022EC2F4`；`0x022EC22C cmp ip,#0x1b` → `0x022EC230 bgt 0x022EC2F4`；`0x022EC234 b 0x022EC2A8`（分发表）。→ 仅 **4..0x1B** 进分派；<4 或 >0x1B 落 0x022EC2F4。
- 与旧文互证：`a1a_report.md`:76“SVC 4..0x1B 用它当 svc 号”；`snippet_s78.md`:94/97“A9 的 SVC #0-#3 是「致命错误转储」”；`P4a-syscall-80044D00.md`:88–90“<4 → panic、>27 → panic”；`night_log.md`:148（0x022F753C 异常转储）。

**C-Core 侧（静态镜像 0x020D8B98，运行时搬到 ITCM 0x377C；本次反汇编）**：
- `0x020D8BB4 subs r1,r1,#6` → `0x020D8BB8 bmi 0x20D8D14`（0x20D8B98+0x17C = ITCM **0x38F8**）→ SVC 0..5 走 0x38F8 → 0x0100F800 → 0x020B4EC4（m33_report:26–27、45–46）；
- `0x020D8BBC cmp r1,#0xa` → `0x020D8BC0 ldrls pc,[pc,r1,lsl#2]` → 表在 0x020D8BC8（=ITCM 0x37AC）：`d8370000…` = 0x37D8 / 0x37F4 / 0x380C / 0x381C / 0x3834 / 0x384C / 0x3870 / 0x3898 / 0x38C0 / 0x38D0 / 0x38E4（11 项，与 m33_report:31–32 完全一致）。→ SVC 6..0x10 走 0x37AC 表（0x381C 是 c7 等待循环，E52 修的就是它）。
- 出处对应：m33_report:24–32 给出 `0x377C` 的同一串指令/表；m24_core1boot_report:414 记“C-Core 自己号段 0..5 → 0x020B4EC4”。

**抽查结论**：A9 的 4..0x1B 与 0..3 致命、C-Core 的 0..5 / 6..0x10 都有出处；静态字节与旧运行时报告一致。本项没有重新运行模拟器（时间/避免抢 CPU）。

### B1-14 — 宿主辅助 / 偏离清单（对照 F1–F5）

| 项 | 改了什么（代码行） | 等价于什么 | 真机是否允许 | 与 F1–F5 |
|---|---|---|---|---|
| E48 `--core2-fatal` | `core2boot.py`:272–274：`L1[0] &= ~0x10`（0x912→0x902）、`0x3008005D=0x04`；257–289 手动投递：CPSR=(cpsr&~0x1F) OR 0x17 OR 0xC0、SPSR=cpsr、LR=pc+4、PC=0x0C | 清 XN=改固件页表权限位（只改 XN，AP 仍 2）；UART ready=补未建模硬件；投递=按 ARM 异常入口语义补 CPU 该做的活 | 真机不会替你清 XN / 补 UART；原样会因 XN 自循环锁死（边界 10）；异常投递本身符合 ARM（LR=pc+4，Table 10.7） | F1 ✅ 一致（F1 的“两处宿主辅助”= 清 XN + UART；投递为③） |
| E52 `--core2-svc-fw` | `core2boot.py`:236–251：在 SCTLR_NEXT 后取 L1[0] 清 bit4；地址 0x381C/0x3834 时置 CPSR.Z=1 并 PC=addr+4（跳过 `mrc p15,0,apsr,c7,c10,3; bne`） | 清 XN 同上；c7 等待循环=假装 cache 维护完成 | 真机做真维护会耗时；真机原样 XN=1 仍会锁死（E52 是带 assist 的诊断） | F2 ✅ 一致 |
| `--core2-diag` | `core2boot.py`:215–218：地址==0x020B4D44 时 `PC=0x020B4D48`（跳过第 16,480 条的 SCTLR 写） | 让 MMU 不开、物理寻址继续跑 | **非真机语义**（诊断） | F3 ✅ 一致 |
| 默认 SVC 直投 `svc_entry="lr_pc"` | `secondcore.py`:229–296：intno==2 → CPSR 0x13、SPSR=旧、LR=pc（已越过 SVC，符合真实 LR_svc）、PC=0x020B4EC4；`core2boot.py`:181 写死 | 跳 0x08→0x377C 向量前奏，直接进分派器 | 模拟器偏离（真机 MMU 开后向量 XN 会锁死） | F4 ✅ 一致 |
| cache 维护时序 | 无建模；E52 直接“已完成” | 分派语义等价、时序不等价 | 真机耗时不建模 | F5 ✅ 一致 |

**复核**：逐行读 `core2boot.py`（181、215–218、236–251、257–289、291–306）、`secondcore.py`（223–296）与 m31_report/m34_report/m41_report；和 `docs/PENTAX-K3II-保真度清单-2026-12-15.md`:15–19 的 F1–F5 对照无差异。E48/E52 的实测数字：E48 42 UART 写、2227 条、0x376C；E52 1104 次重定向、1104 次命中 0x377C、等待循环补 1 次、里程碑 9/9（m34_report:24–29、m31_report:45–54）。**注意**：E48 的 `fatal_exec` 是只在 `mmu="strict"` 下可用（`core2boot.py`:171–172）；`svc_mode="firmware"` 也只在 strict 下（175–176）。

---

## 与 v16 §15.6（边界 9–15）/ v17 §5（边界 16–22）冲突扫描

| 出处 | 原文要点 | 与本次结论 |
|---|---|---|
| v16 §15.6 第 9 条（:499） | `--core2-fatal` 含两处宿主辅助（清 XN、补 UART ready），是假设检验+补缺失硬件，不是默认语义 | 一致；E48 之后“假设检验”措辞略旧（已成执行实测），非错 |
| v16 §15.6 第 10 条（:500） | SVC 直投是偏离；真机 MMU 开后向量区 XN，任何异常双重故障锁死 | **一致**（B1-10、B1-14） |
| v16 §15.6 第 14 条（:504） | cache 维护真机耗时，模拟器立即完成 → 分派语义等价、时序不等价 | 一致 |
| v16 §15.6 第 15 条（:505） | 清 XN 顺带放松 AP → 已划掉（E54 作废） | 已正确作废；清 XN 只改 bit4，AP=2 不变（m41_report:120） |
| v16 §10.5（:235–236） | “「打印 + b .」只在 MMU 关（早启动阶段）成立” | **需限定**：在固件原样页表下成立；E48 自己就是 MMU 仍开、清 XN 后打印成功。建议改为“在固件原样权限（未清 XN）下只有 MMU 关时能走到打印”。不是 E55 |
| v16 §16（:546–547） | 边界 10/14 仍成立；E48/E52 单一 XN 改动+第二处宿主辅助 | 一致 |
| v17 §4（:93） | 同上 | 一致 |
| v17 §5 第 17 条（:100） | E54 更正；边界 10/14 仍成立 | 一致 |
| v17 §5 第 19 条（:102） | G4 未独立完成（m42 无产物、清单 ⏳） | 过时（本次 part C 即补课产物之一），需 root 更新；非事实冲突 |
| v17 §5 第 22 条（:105） | E54「真机」按规范读法，未在真机验证；其余真机语义未逐条审计 | 一致（本文件 B1-10 的“与规范一致”同样不是真机实测） |
| v17 §5 第 16、18、20、21 条（:99,101,103–104） | 会话中断、G2 统计、产物丢失、图集 | 与 B1-10..14 无冲突 |
| 保真度清单 F1–F5、F10–F12、F24–F25、F34（:15–19,29–31,48–49,63） | 宿主辅助/更正/负结论 | 一致（F24/F25 与 B1-11、B1-10 对齐） |

> 扫描方法：grep `双重故障|lock.?up|取向量|边界 10|边界 15` 全仓（命中 17 处，均为已更正/已限定版本）；逐条读 v16 §14.3/§15.6/§16、v17 §4/§5、保真度清单。

---

## 待 root 处理 / E55 候选 / 遗留

1. **E55 候选（B1-12）**：`k3ii/engine/secondcore.py`:204–205 的 intno 注释错：①“ARM 异常向量号”应为“QEMU `exception_index`（`EXCP_*`）”；② `6=IRQ, 7=FIQ` 应为 `5=IRQ, 6=FIQ, 7=BKPT`，另 `1=UDEF` 在装了 INSN_INVALID 钩子的本环境走 `UC_HOOK_INSN_INVALID` 不经 INTR，`13=SMC` 已实测。`EXC_TABLE`（:62–68）的 `6:("irq",…)` 同类标签错、缺 5 的条目 —— 若启用 `svc_entry="exc"` 会误投。建议 root 按 §B1-12 的建议统一改注释/标签＋可选小测试（不要改已实测的 2/3 行为）。
2. **非 E55 的措辞**：v16 §10.5:235–236（及 m31_report:76 同句）“打印 + b . 只在 MMU 关成立”建议改成“在固件原样页表（未清 XN）下”。“双重故障”作为俗称可保留，建议加注“ARMv7-A 无 double-fault 异常，实为 pabt 向量取指自循环”。
3. **待 root 更新**：v17 §5 第 19 条“G4 未独立完成”、§6 第 2 条把本 part C 记为已补（仅 Part C；其余 Part A/B/D 见别的子代理）。保真度清单 §5 的 ⏳ 行可补“部分独立复核（Part C: F1–F5、F10–F12、F24–F25、F34）”。
4. **遗留 / 未验证**：① 真机未复现（B1-10 按规范推导；与 E54 同口径 v17:105）；② 未重新运行 m33/m34/m24 的模拟器实验（只重读报告 + 静态反汇编；CPU 让给 soak）；③ 未审计超出 Part C 的 B1 其余条目（1–9、15+）；④ `EXC_TABLE` 其余条目（1=undef 等）的实际可达性未测；⑤ `intno=4 DataAbort / 5 IRQ / 6 FIQ` 未实测（仅源码枚举），本报告只在映射表层面引用源码。

**本次用到的独立命令（可复跑，均轻量）**：
- `& $PY -c "<base64 解码的 Unicorn 合成校准脚本>"` → 输出 `svc#5 intr=[2] / udf+INV intr=[] invalid=[0x100000] UC_ERR_INSN_INVALID / udf noINV intr=[] / bkpt intr=[7,7] / smc intr=[13]`（unicorn 2.1.4）
- `& $PY -c ...` capstone 静态反汇编 `_analysis/p0_image.bin` @0x022EC1D0..0x022EC260、@0x020D8B98..（见 §B1-13）；搜索 `03002de900104fe1` 唯一命中 off 0xD8B98。
- 读 `_analysis/m31i_out.txt`、`m31_report.md`、`m41_report.md`、`m33_report.md`、`m34_report.md`、v16 §10/§14/§15.6/§16、v17 §4/§5、保真度清单；读 Unicorn 2.1.4 源码（jsdelivr 镜像）与 ARM DDI0406C（documentation-service JSON，`?lang=en&rev=c`）。

> 未改任何代码/文档/镜像；未 git add/commit；本文件是唯一写入。