# m42 part B — SVC 向量链 · cache 等待循环 · User 模式进入 · 0x3C→0x40 链

> 审计人：g4-svc-chain ｜ 时刻：2026-12-15 23:49:27（Get-Date 现算，Asia/Shanghai） ｜ 只读复核；未改任何代码/文档
> 范围：`docs/PENTAX-K3II-自主长程计划-v17.0-2026-12-15.md:170–173` 的 B1-6/7/8/9。复核时 HEAD=261dcb6。
> 独立手段：现读 `_analysis/p0_image.bin`（按 init 表映射到低 ITCM / 代码 SRAM）用 capstone 5.0.7 反汇编；Unicorn 2.1.4 微实验（单条指令级，<1 s）；新跑 60,000 条轻量第二核 trace（1.40 s）；QEMU v8.2.0 / Linux v6.6 源码原文（URL 见文末 §外部规范出处）。

## 结论摘要（一句话 + 是否有错需要 E55）

B1-6/7/9 的主声明成立（SVC 的 LR=下一条、0x08→0x377C、`movs pc,lr` 按 SPSR 返回；test-and-clean 循环 skip+Z=1 等价于「已清干净」但不等时序；thunk→0x3C→0x40→代码 SRAM 链通，0x40=fault+4 来自 pabt 的 LR 语义）。
**B1-8 有一处措辞级错误（E55 候选）**：`0x020B5158 subs pc,lr,#4` 的**直接结果**是 `CPSR=0x00000010`（SPSR=0x10 → 进 User/ARM），不是 `0x20000010`；`0x20000010` 出现在随后第 **59334** 条起（C 位由后续比较指令置位）——418,334 条时确实是 0x20000010（m41 实测）。
另两条轻微项：① SVC 入口的 CPSR 掩码写 `0xC0`（I+F），ARM/QEMU 的 SVC 入口只置 I → 代码偏离（E55 候选，不影响已审声明）；② 「`b 0x40`」的写法不准确（0x40 是顺序的 `bl 0x0100F564`，不是分支）。

## 逐条 verdict

| # | 声明（旧文出处） | 现在依据（文件:行 / 报告节） | 独立复核动作与结果 | verdict | 备注 |
|---|---|---|---|---|---|
| **B1-6** | SVC 向量路径：`svc_entry="lr_pc"` 给 LR=pc（已越过 SVC 指令）、SPSR、SVC 模式；0x08→0x377C；`movs pc,lr` 返回（v17 计划:170；v16:345–375；m33:14–50） | `secondcore.py:260–292`；低 ITCM `0x08/0x28/0x377C` 反汇编（init#00 → `p0_image.bin` 0xD541C 起）；`core2boot.py:194–201,252–255,297–306`；`m34_result.json`（vector） | 现读反汇编：0x08=`E59FF018 ldr pc,[pc,#0x18]` → 0x28=0x377C；0x377C `mrs r1,spsr; tst r1,#0x20; ldreq r1,[lr,#-4]; subs r1,#6; bmi 0x38F8; …; ldrls pc,[pc,r1,lsl#2]`。Unicorn 微实验：SVC@0x1000 → hook pc=0x1004。QEMU helper.c:10841–10847：SVC `offset=0`（LR=下一条）、`mask=CPSR_I`、SPSR=旧 CPSR、mode=SVC；`movs pc,lr` 微实验 + QEMU translate.c:5487–5507/2910–2912 确认 CPSR←SPSR。m34 实测 vector 1104/1104/1103、9/9 里程碑、0 异常。 | 已实测+与规范一致 | 附带 E55 候选：CPSR 置 `0xC0`（I+F）比 ARM 多置 F（应只 `0x80`）。「直投」= 直跳 0x020B4EC4，跳过 0x08/0x377C，且把 SVC 6..0x10 送去 dispatcher（>5 直接 movs pc,lr）→ 这才是偏离本体 |
| **B1-7** | cache 维护等待循环 0x381C/0x3834：跳过 + 置 Z=1 等价于「已完成」；分派语义等价、时序不等价（v17 计划:171；v16:351–352,370–371,504；m34:12–13） | `p0_image.bin` 低 ITCM 0x381C/0x3834 现读；`core2boot.py:197–198,248–251`；`m34_result.json` `wait_assists={"14364":1}`；QEMU helper.c:4440–4451 | 现读：0x381C = `7aff17ee mrc p15,0,apsr_nzcv,c7,c10,3` + `fdffff1a bne 0x381C`；0x3834 = `c7,c14,3` 版。表 0x37AC 第 4/5 项 ⇒ 0x381C=SVC 9、0x3834=SVC 0xA 的 handler。QEMU：TC_DCACHE/TCI_DCACHE resetvalue=1<<30（"no dirty cache lines"）→ bit30→Z=1 即出口。Unicorn 2.1.4 裸测：两 MRC 抛 `UC_ERR_INSN_INVALID`（不是返回 0），MCR c7 是 NOP → 无 assist 时 on_invalid（secondcore.py:157–160）PC+=4 → Z 不变 → bne 回 0x381C 死循环（m33b_out final_pc=0x381C）。assist 置 Z、PC=addr+4 → bne 不跳 → 照常 DSB/pop/movs pc,lr。 | 已实测+与规范一致 | 「轮询的寄存器」= CP15 c7,c10,3 / c7,c14,3（TC_DCACHE / TCI_DCACHE）；不是普通状态位轮询而是 test-and-clean 收敛循环（每执行一次清一行，bit30=0 继续；【推断】）。「等价」只对分派/控制流/返回状态成立；真机要真的清 cache 并耗时 → 时序不等价（边界 14 成立） |
| **B1-8** | User 模式进入：`0x020B5158 subs pc,lr,#4` 使 CPSR=0x20000010（v17 计划:172；v16:31,958） | `p0_image.bin` 0xB5158 反汇编；QEMU translate.c:5465–5485,2896–2913；新 60k trace；`m41_report.md:79–82` | 反汇编：0x020B5158 = `04f05ee2 E25EF004 subs pc,lr,#4`；前文 0x020B5144 `ldm sp,{lr}^`。新 trace（60,000 条，1.40 s）：第 59311 条执行前 PC=0x020B5158、CPSR=0x200000D2（IRQ）、SPSR=0x00000010、LR=0x020B0670 → 下一条（59312）PC=0x020B066C、**CPSR=0x00000010**。之后 59323→0x40000010、59328→0x60000010、**59334→0x20000010**；418,334 的 0x20000010 与此一致。微实验：CPSR=0x200000D3/SPSR=0x20000010/LR=0x40008120 → 一条后 PC=0x4000811C、CPSR=0x20000010。 | 有错（E55 候选） | 「使 CPSR=0x20000010」应改为「CPSR ← SPSR=0x10（User/ARM/标志全 0）；0x20000010 出现在 59334（C 位由后续指令置）」。v16:958 的「SPSR=0x10」正确。0x20000010 位解码：N=0 Z=0 **C=1** V=0；T=0；M=0x10=USR；I=F=A=0。 |
| **B1-9** | 0x3C/0x40 路径：thunk 0x0100F3A8 → `b 0x3C` → `b 0x40` → 代码 SRAM；0x40=故障+4（LR 语义）（v17 计划:173；E41/E48；m25_core1_report:22–24） | init#05 映射后 0x0100F3A8 反汇编（文件 0xE7C08）；低 ITCM 0x3C/0x40；0x0100F564；0x02027464；QEMU helper.c:10850–10858,10690 | 现读：0x0100F3A8 `23c3bfea EABFC323` = `b 0x3C`；0x3C `E92D4070 push {r4,r5,r6,lr}`；0x40 `EB403D47 bl 0x0100F564`（不是 `b`）；0x0100F564 `EA405FBE b 0x02027464`；0x02027464 `ldr r1,[pc,#0x18]; str r1,[r0]; bx lr` → 回 0x44。QEMU pabt `offset=4` ⇒ LR=fault+4=0x3C+4=0x40；0x3764 `mov r0,lr` → 打印 `…PC-00000040!`（m31:47–53）。 | 已实测+与规范一致 | 措辞：「`b 0x40`」不存在；应为「0x3C push → 顺序 0x40 的 bl 0x0100F564 → b 0x02027464 → bx lr → 0x44 → 代码 SRAM」。另：m25_core1_report:162–168 的向量表整体错位一格（见下） |

## 详细证据（每条 3–10 行；命令/输出/引用）

### B1-6 — SVC 向量路径与「直投 vs 向量」

- **低 ITCM 现读**（init#00：0x020D524C 第 0 项 src=0x020D541C→dst=0x0 len=0x3DC0；`p0_image.bin` 文件偏移 0xD541C+VA，capstone 5.0.7）：0x08 `18f09fe5` = `E59FF018 ldr pc,[pc,#0x18]` → 读 0x28=`0x0000377C`；同法 0x0C→0x2C→0x3764、0x10→0x30→0x3770、0x04→0x24→0x3758、0x18→0x34→0x3640、0x1C→0x38→0x3754（0x00→0x20→0x02000000）。0x377C：`push {r0,r1}` → `mrs r1,spsr` → `tst r1,#0x20` → `ldrhne r1,[lr,#-2]`/`ldreq r1,[lr,#-4]` → `bic` → `subs r1,#6` → `bmi 0x38F8` → `cmp r1,#0xa; ldrls pc,[pc,r1,lsl#2]`；0x38F8 `pop {r0,r1}; b 0x0100F800`；0x0100F800 是 `b 0x020B4EC4`（=SVC_DISPATCH）。
- **写状态机**（`secondcore.py:260–292`）：`old=CPSR` → `CPSR=(old&~0x1F)|0x13|0xC0` → `SPSR=old` → `lr_val=pc`（`if svc_entry in ("lr_pc","direct_table")`；266–274 注释「UC_HOOK_INTR 触发时 PC 已经越过 SVC 指令」）→ `LR=lr_val; PC=target`。目标：`intno==2 → target=SVC_DISPATCH`（229–230）；`vector` 时改 `SVC_VECTOR`（243–244）。
- **Unicorn 微实验**（2.1.4，<1 s）：页 0x1000 放 `EF000003 (svc #3); E3A00001 (mov r0,#1)`，CPSR=0x20000010 跑 1 条 → UC_HOOK_INTR 回调里 `intno=2, pc=0x1004, cpsr=0x20000010, lr=0`。⇒ (a) 回调时 PC 已是下一条（SVC@0x1000+4）；(b) Unicorn 自己**不改** CPSR，必须由 on_intr 写。`lr_val=pc` 正确。
- **ARM 语义**（QEMU v8.2.0 helper.c:10841–10847 `case EXCP_SWI`）：`new_mode = ARM_CPU_MODE_SVC; addr=0x08; mask=CPSR_I; /* The PC already points to the next instruction. */ offset=0`。take_aarch32_exception（10633–10649）：`spsr=cpsr_read` → 只改 M 与 `daif |= mask`（**只 I**；F 不变）。⇒ LR_svc=下一条指令（ARM 态 SVC 地址+4）、SPSR=旧 CPSR、M=0x13、I=1。
- **`movs pc,lr` 返回**：QEMU translate.c:5487–5507（MOV S=1、Rd=15 → `a->s=0`「There is no writeback of nzcv to PSTATE」、`STREG_EXC_RET`）→ 2910–2912 `gen_exception_return → gen_rfe(pc, SPSR)` → 2896–2906（存 PC 后 `cpsr_write_eret(SPSR)`）。微实验：CPSR=0x200000D3、SPSR=0x20000010、LR=0x020B4EC4，执行 `E1B0F00E` 后 `PC=0x020B4EC4, CPSR=0x20000010`。✓
- **已存实测**：`m34_result.json` `cases.vector`：`svc_redirected=1104, handler_hits=1104, dispatch_hits=1103, wait_assists={"14364":1}, svc={"2":1104}, unknown_intr=None, final_pc=0x020B0CF0`；9 个 milestone 与直投相同（m34_report.md:18–27）。⇒ 清 XN + c7 assist 后 0x08→0x377C 路径真跑通（1104 次）；direct=1175 次全 dispatch（handler 0）。
- **「直投 vs 向量」偏差（明确版）**：默认 `boot()` 用 `SecondCore(..., svc_entry="lr_pc")`（core2boot.py:181；secondcore.py:82）→ intno=2 时 PC 直接写 0x020B4EC4（secondcore.py:229–230），**不经 0x08 取向量、不经 0x377C 的 T 位测试/取号/号段分支**。更关键：**SVC 6..0x10 也被送 0x020B4EC4** —— 该处分派器 `ldr r2,[lr,#-4]; bic #0xff000000; cmp r2,#5; ldrls pc,[r3,r2,lsl#2]; movs pc,lr`（0x020B4EC4–0x020B4ED8），号 >5 直接 `movs pc,lr` 返回，于是固件的 cache 维护 handler（含 0x381C/0x3834）在直投下**整段被绕过**。vector 侧：SVC 0..5 → 0x38F8 → 0x0100F800 → 0x020B4EC4（同一个 dispatcher）；SVC 6..0x10 → 0x37AC 表。
- **附带发现（E55 候选，轻微）**：SVC 入口写 `(old&~0x1F)|0x13|0xC0`（I+F）→ 从 User 0x20000010 进入得 `0x200000D3`；按 QEMU 的 `mask=CPSR_I` 应为 `0x20000093`（F 保持 0）。同一 `|0xC0` 还在 `svc_entry=="exc"`（secondcore.py:215）与 core2boot fatal（:275，abort 应 A+I 即 0x180，不是 I+F）。影响面：handler 内 F 被多关；`movs pc,lr` 从 SPSR 恢复后无残留。建议改 0xC0→0x80（SVC）、0xC0→0x180（abort），root 决定是否进 E55。

### B1-7 — cache 维护等待循环 0x381C / 0x3834

- **循环原文**（`p0_image.bin` 经 init#00 的 0x3DC0 字节拷到低 ITCM；文件偏移 0xD541C+VA；capstone 结果）：

  `0x381C  7aff17ee  mrc p15, #0, apsr_nzcv, c7, c10, #3`
  `0x3820  fdffff1a  bne 0x381C`
  `0x3824  0000a0e3  mov r0, #0`
  `0x3828  9a0f07ee  mcr p15, #0, r0, c7, c10, #4   @ DSB`
  `0x382C  0300bde8  pop {r0,r1}`
  `0x3830  0ef0b0e1  movs pc,lr`
  `0x3834  7eff17ee  mrc p15, #0, apsr_nzcv, c7, c14, #3`
  `0x3838  fdffff1a  bne 0x3834`   （尾同 0x383C–0x3848：mov r0,#0; DSB; pop; movs pc,lr）

- **号段对应**（表 0x37AC 现读 11 字 = 0x37D8,0x37F4,0x380C,0x381C,0x3834,0x384C,0x3870,0x3898,0x38C0,0x38D0,0x38E4；`subs r1,#6` 后 r1=SVC−6 → `ldrls pc,[pc,r1,lsl#2]`）：**0x381C = SVC 9 的 handler**，**0x3834 = SVC 0xA**。前一个 SVC 8（0x380C）是 `mcr p15,0,r0,c7,c6,0`（invalidate all D/U）；SVC 0xB–0xD 是 by-MVA 的 invalidate/clean/clean+invalidate 循环（0x384C/0x3870/0x3898，分别 c7,c6,1 / c7,c10,1 / c7,c14,1）；0xE=DSB；0xF/0x10 改 SCTLR bit2。
- **被轮询的「寄存器」**：CP15 **c7,c10,3**（0x381C；ARM 名 "Test and clean data cache"，QEMU 名 `TC_DCACHE`）与 **c7,c14,3**（0x3834；test, clean and invalidate，QEMU 名 `TCI_DCACHE`），opc1=0。目的寄存器写 `APSR_nzcv` ⇒ 读值 bit[31:28] → N,Z,C,V（Linux uapi/asm/ptrace.h:84–87：V=28,C=29,Z=30,N=31）。QEMU helper.c:4440–4451：`TC_DCACHE .crn=7,.crm=10,.opc1=0,.opc2=3, resetvalue=(1<<30)`，`TCI_DCACHE … .crm=14, .opc2=3`；注释 "The cache test-and-clean instructions always return (1 << 30) to indicate that there are no dirty cache lines." ⇒ **bit30=1 → Z=1 → bne 不跳 = 出口**。
- **语义纠正（措辞）**：这不是「读某个完成位」的普通轮询，而是 **test-and-clean 的收敛循环**：每次执行在有脏行时清一行并回 bit30=0（继续），全干净后回 bit30=1（退出）。【推断：逐次清一行的细节来自指令名/语义常识，未取到 ARM ARM 原文逐字；QEMU 的常量 1<<30 与注释可复核。】
- **Unicorn 2.1.4 实测**：裸实例执行 `mrc p15,0,apsr,c7,c10,3` 或 `c7,c14,3` → `UC_ERR_INSN_INVALID`（**不是返回 0**）；而 `mcr p15,0,r0,c7,c6,0` / `c7,c10,4`（DSB）等 MCR 被接受（NOP，OK）。secondcore 的 `on_invalid`（secondcore.py:157–160）对非法指令 `PC+=4` → 到了 0x3820 的 `bne` 时 Z 仍 0 → 跳回 0x381C → 死循环。故旧说「Unicorn 不置完成位」方向对、机制应写「该 MRC 未实现 → on_invalid 跳过 → Z 不变 → bne 原地循环」（m33b_out final_pc=0x381C；m33:16）。
- **assist 原文**（core2boot.py:197–198, 248–251）：`WAIT_LOOPS=(0x381C,0x3834); Z_BIT=0x40000000`；on_code 命中地址 → `CPSR |= Z_BIT`；`PC = address+4`；`waits[address]+=1`。⇒ 0x3820 的 bne 不跳（Z=1）→ 0x3824 起照跑：mov r0,#0 → DSB → pop {r0,r1} → movs pc,lr。`m34_result.json` 的 `wait_assists={"14364":1}`（14364=0x381C；0x3834 本轮未走到，1104 次 SVC 中只到过 SVC 9）。
- **等价性**：**分派语义等价**——控制流从与「干净完工」同一出口返回，后续 0x3824 起的序列一致；返回用 `movs pc,lr` 从 SPSR 恢复 CPSR，所以被 OR 进 Z（以及未改的 N/C/V）不会外泄。**时序不等价**——真机确实要清/无效化 D-cache（并可能被中断、要多次循环），模拟器既没清也瞬间过（Unicorn 的 MCR 是 NOP）；若真机有脏数据，跳过不保证访存可见性（本模拟器无 cache 模型，所以没有这个状态）。⇒ 「边界 14 成立」。

### B1-8 — User 模式进入：`0x020B5158 subs pc,lr,#4`

- **指令现读**（`p0_image.bin` 文件偏移 0xB5158）：`04f05ee2` = 0xE25EF004 = `subs pc, lr, #4`。上下文：0x020B5144 `ldm sp,{lr}^`（用户态 LR）→ 0x020B5150 `ldr sp,[pc,#0x58]` → 0x020B5154 `ldr sp,[sp]` → **0x020B5158 `subs pc,lr,#4`**。属异常返回收尾（前面已用 `ldm sp,{sp}^ / ldm sp,{lr}^` 恢复用户 SP/LR）。
- **语义（为什么是异常返回）**：QEMU translate.c:5465–5485：SUB 且 `a->rd==15 && a->s` 且非 User/EL2 → 「`a->s=0`（no writeback of nzcv）」+ `STREG_EXC_RET` → 2910–2912 `gen_exception_return` → 2896–2906 `gen_rfe(pc, SPSR)`：先写 PC，再 `cpsr_write_eret(SPSR)`（**CPSR←SPSR**）。所以 `SUBS PC, LR, #4` 是异常返回惯用法：IRQ 的 LR=下一条+4（QEMU helper.c:10871–10881 `EXCP_IRQ … offset=4`）→ `LR−4` 恰回到被打断的指令。
- **Unicorn 微实验**（指令字原样）：设 CPSR=0x200000D3、SPSR=0x20000010、LR=0x40008120，跑 1 条 → `PC=0x4000811C, CPSR=0x20000010`。✓（S 位→SPSR 覆盖 CPSR；且 SUB 的 NZCV 不回写）。
- **新 60,000 条 trace（独立，1.40 s）**：`Cpu(img)`+`SecondCore(entry=0x02000200, svc_entry="lr_pc")`；自旋第 2 圈写 `0xA55A5AA5` 到 0xC0001FFC（同 core2boot 交班字）；逐条在 on_code 读 CPSR。**第 59311 条**（1-based，地址 0x020B5158）执行前：CPSR=**0x200000D2**（IRQ 0x12，I=F=1，C=1）、**SPSR=0x00000010**、LR=0x020B0670。**下一条 59312**：PC=**0x020B066C**、CPSR=**0x00000010**（User、ARM、全零标志）。首次进 User 与旧文「59,312 条」吻合。
- **之后 flag 变化**（同一条 trace）：59323→0x40000010（Z=1）；59328→0x60000010（Z,C）；**59334→0x20000010**（C=1,Z=0）；60,000 末=0x80000010。⇒ **0x20000010 不是 `subs` 的直接结果**，是之后用户代码的比较指令把 C 置 1 得到；m41_report.md:79–82 在 418,334 观测的 CPSR=0x20000010 与此一致。（v16:958「SPSR=0x10」是对的；v17 计划:172 的「使 CPSR=0x20000010」应改。）
- **CPSR=0x20000010 位解码**（Linux uapi/asm/ptrace.h:56,78–87；PSR_C_BIT=0x20000000 在第 85 行、USR_MODE=0x10 在第 56 行）：**N=0**（bit31）、**Z=0**（30）、**C=1**（29）、**V=0**（28）；**T=0**（bit5 → ARM 态）；**M[4:0]=0x10 → USR_MODE**；I=0（bit7）、F=0（6）、A=0（8）、E=0（9，little-endian）、J=0（24）、Q=0（27）、GE=0（19:16）、IT=0（15:10）。⇒ User 模式、ARM 态、IRQ/FIQ 开（I=F=0）。C=1 只是用户态先前 ALU 的遗留标志，并非被 SUB 的 0x4000811C 运算结果。
- **结论/建议**：把「`0x020B5158 subs pc,lr,#4` 使 CPSR=0x20000010」改成「该指令从 SPSR_irq（=0x10）恢复 CPSR → User/ARM；随后第 59334 条起 C=1，故 418,334 时 CPSR=0x20000010」。属**措辞级 E55 候选**（不是仿真错误；不改变 E39/E54 结论）。

### B1-9 — 0x3C / 0x40 链与「故障+4」

- **thunk**（init#05：0x020DAC60→0x01002400 len 0xD898 ⇒ 0x0100F3A8 在 `p0_image.bin` 文件偏移 0xE7C08）：`23c3bfea` = 0xEABFC323 = **`b 0x3C`**。算式：0x0100F3A8+8 + sign_extend24(0xBFC323)<<2 = 0x0100F3B0−0x100F374 = 0x3C。它是一排 `b` 跳板表的一项（邻项 0x0100F3AC b 0xD8、0x0100F3B0 b 0x3B4 …；0x0100F3A4 b 0x258）。
- **0x3C → 0x40**（低 ITCM）：0x3C `70402de9` = `E92D4070 push {r4,r5,r6,lr}`；0x40 `473d40eb` = `EB403D47 bl 0x0100F564`（目标 = 0x40+8+0x100F51C = 0x0100F564）。**没有 `b 0x40` 这条分支**：0x40 只是 0x3C 那条 push 之后顺序执行的下一条指令（也正是 pabt 的 LR 值，见下）。
- **0x40 → 代码 SRAM**：0x0100F564（SRAM 内）`be5f40ea` = `b 0x02027464`；0x02027464 `18109fe5 ldr r1,[pc,#0x18]; 001080e5 str r1,[r0]; 1eff2fe1 bx lr` → `bx lr` 返回 0x44（0x40 的 `bl` 设的 LR）→ 0x44 `mov r4,r0` 继续。⇒ 链：thunk → 0x3C → 0x40 → 0x0100F564 → 0x02027464 → 0x44（与 m25_core1_report:22–24 一致；干净实例实测见 m25_core1_report:24）。
- **0x40 为什么是「故障+4」**：pabt 取指失败发生在 **0x3C**（User 模式取 XN=1 的 client 页，m41:79–82）。ARM pabt 的 LR_abt = **故障地址 + 4**：QEMU helper.c:10850–10858 `EXCP_PREFETCH_ABORT → new_mode=ABT; addr=0x0C; mask=CPSR_A|CPSR_I; offset=4`；10690 `env->regs[14]=env->regs[15]+offset`（当时 regs[15]=0x3C）⇒ **LR=0x40**。固件 pabt handler 0x3764 第一条 `0e00a0e1 mov r0,lr`（就是传 LR）→ `bl 0x0100F7F8` → 0x020B5278 打印串（m31_report:47–53 实测原文 "C Core Prefech Abort before PC-00000040!"）。⇒ 打印的「PC」其实是 LR=故障+4，不是故障地址 0x3C；标准返回才做 `subs pc,lr,#4` 回到 0x3C 重新执行（0x3754 的 FIQ 向量就是这条惯用法）。
- **另：旧向量表整表错位**（附带 E55 候选）：m25_core1_report.md:162–168 的「0x00→0x3758、0x08→0x3764、0x0C→0x3770、0x10→0x3640、0x18→0x3754」整体错位一格（漏 0x04 undef、0x1C fiq 两项）。本次实读（上面 B1-6 第一条）为 0x04→0x3758、0x08→0x377C、0x0C→0x3764、0x10→0x3770、0x18→0x3640、0x1C→0x3754 —— 与 v16 §10.4 的「没有错位」一致。建议给 m25_core1_report §7.1 加【E55 更正】。

## 外部规范出处（本次下载到 %TEMP%\m42refs\ 逐行核对；仓库未改）

- QEMU v8.2.0 `target/arm/helper.c` — https://raw.githubusercontent.com/qemu/qemu/v8.2.0/target/arm/helper.c
  - 10619–10697 `take_aarch32_exception`（10633 `spsr=cpsr_read`、10637 mode、10649 `daif |= mask`、10690 `regs[14]=regs[15]+offset`）
  - 10790–10964 `arm_cpu_do_interrupt_aarch32`（10841–10847 SVC：offset=0、mask=CPSR_I；10850–10858 pabt：offset=4、mask=A+I、addr=0x0C；10860–10869 dabt：offset=8）
  - 4440–4451 `TC_DCACHE / TCI_DCACHE`（resetvalue 1<<30；注释 "no dirty cache lines"）
- QEMU v8.2.0 `target/arm/tcg/translate.c` — https://raw.githubusercontent.com/qemu/qemu/v8.2.0/target/arm/tcg/translate.c
  - 5465–5485 `DO_ANY3(SUB,…)`（rd=15 && s → a->s=0 no nzcv writeback; STREG_EXC_RET）；5487–5507 `DO_ANY2(MOV,…)`（`movs pc,lr` 同）
  - 2896–2913 `gen_rfe / gen_exception_return`（store PC；`cpsr_write_eret(SPSR)`）
- Linux v6.6 `arch/arm/include/uapi/asm/ptrace.h` — https://raw.githubusercontent.com/torvalds/linux/v6.6/arch/arm/include/uapi/asm/ptrace.h
  - 56 `USR_MODE 0x10`、57 `SVC_MODE 0x13`、67 `MODE_MASK 0x1f`、69–87 `T/F/I/A/E/J/Q/V/C/Z/N` 位定义（C=0x20000000、Z=0x40000000、N=0x80000000）
- Linux v6.6 `arch/arm/mm/cache-v7.S` — https://raw.githubusercontent.com/torvalds/linux/v6.6/arch/arm/mm/cache-v7.S（165/346/381/403 行的 c7,c14,2 / c7,c14,1 / c7,c6,1 / c7,c10,1 注释旁证 MVA 维护编码）
- 【未取到】ARM ARM DDI0406C 原文：developer.arm.com 文档路径本次全部 302 到 support.arm.com / 404（web_search 接口 401），故「规范」以 QEMU v8.2.0 + Linux v6.6 头文件为准；「test-and-clean 每执行一次清一行」标【推断】。

## 待 root 处理 / E55 候选 / 遗留

**E55 候选（按重要性）**
1. **B1-8 措辞（文档）**：`docs/PENTAX-K3II-自主长程计划-v17.0-2026-12-15.md:172` 「`subs pc,lr,#4` 使 CPSR=0x20000010」→ 直接结果 **0x00000010**（SPSR=0x10）；0x20000010 是 59334 条起（C 被后续指令置 1）的状态。建议改为「CPSR←SPSR=0x10 进 User/ARM；C 位由后续代码置位，418,334 时 CPSR=0x20000010」。
2. **SVC 入口 CPSR 掩码（代码，轻微）**：`k3ii/engine/secondcore.py:261` `(old & ~0x1F) | 0x13 | 0xC0`：QEMU/ARM 的 SVC 入口只置 I（mask=CPSR_I）——从 0x20000010 进入应为 0x20000093，模拟器给 0x200000D3（F 多置 1）。同源 `|0xC0` 见 `secondcore.py:215` 与 `k3ii/host/core2boot.py:275`（pabt 应 A+I=0x180，而不是 I+F=0xC0；这条属 B1-5 的范围）。建议：SVC 0xC0→0x80；abort 0xC0→0x180（并 clear IT/J/IL 若求全）。影响：仅 handler 内 DAIF 窗口（`movs pc,lr` 从 SPSR 恢复，无残留）；不影响本轮任何结论。**是否 E55 请 root 定；未改代码。**
3. **B1-9 措辞（文档/计划）**：`b 0x40` 不存在 —— 0x40 是 0x3C `push` 之后顺序的 `bl 0x0100F564`（也是 LR=故障+4 的数值）。建议写「0x3C push → 0x40 bl 0x0100F564 → …」。
4. **m25_core1_report.md:162–168 向量表错位一格**（与 v16 §10.4 冲突）：0x00→0x3758 / 0x08→0x3764 / 0x0C→0x3770 / 0x10→0x3640 / 0x18→0x3754 是错的；实测 0x04→0x3758、0x08→0x377C、0x0C→0x3764、0x10→0x3770、0x18→0x3640、0x1C→0x3754。建议加【E55 更正】块。

**遗留 / 未验证**
- 未在真机验证（全部为 ARM/QEMU/Linux 规范 + Unicorn 实测）。
- 未复跑 m34/m33 全量（避免与后台 8 次 soak 抢 CPU）；m34 数字取自 `m34_result.json`（已存），本轮独立新跑只有 60,000 条轻量 trace（1.40 s）与 <1 s 的 Unicorn 微实验（SVC hook PC、subs pc,lr、movs pc,lr、c7 MRC 非法）。
- ARM ARM DDI0406C 原文未取到（见上）；「test-and-clean 每次清一行」= 【推断】；「AP/XN/domain」等 E54 部分不在本 part 范围（见 m41）。
- 0x3834（SVC 0xA）本轮 1104 次 SVC 中没走到（wait_assists 只 0x381C=1）；其指令/表项已静态核实，assist 代码对两地址同一分支，但「0x3834 被命中」的实测代价未复现（m34 旧数据亦无）。
