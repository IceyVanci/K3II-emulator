# m42 part A — 第二核 MMU 初始化、SCTLR 解码与 prefetch-abort 异常投递（B1-2..B1-5）

> 审计人：g4-mmu-exc（子代理）｜ 时刻：2026-12-15 23:53:12 +08:00（Get-Date 现算）｜ 只读复核；未改任何代码/文档
> 范围：`docs/PENTAX-K3II-自主长程计划-v17.0-2026-12-15.md`:166-169（§5 B1 表第 2–5 条）。**本文件是本次唯一写入**；未跑全量 pytest、未跑重仿真；所有新算据为静态反汇编/静态字面量/位运算，另与本轮之前已落盘的实测 JSON（`m31b_result.json`、`m31c_result.json`、`m31d_result.json`、`m31g_result.json`、`m31i_result.json`）交叉核对。

## 结论摘要（一句话 + 是否有错需要 E55）

**一句话**：B1-2…B1-5 的主体声明全部成立（SCTLR 位名/位号、DACR=0x5555FFFF、TTBR=0x40000000 与 ROM `0x020CC000`→DRAM `0x40000000` 的 16 KiB 拷贝、pabt 的 LR=故障地址+4、向量 `0x0C`→`0x3764` 与 E48 投递链路）；但发现 **3 处需 root 处理**：① 旧报告 `m25_core1_report.md` §7.1 的向量映射表**整表错位**（文档硬错，E55 候选）；② E48 手写 CPSR 的 **A/F 位与 QEMU v8.2.0 异常入口模型不一致**（A 应置 1 而未置、F 应保持 0 而被置 1；低危，处理器路径与输出不受影响，E55 候选）；③ 任务表述「0x0C 处的字是 0x3764」不准确（0x0C 处是 `ldr pc,[pc,#0x18]`=`0xE59FF018`，`0x3764` 是字面量 `0x2C` 处的值；结论仍对）。无镜像/行为层面的其他硬错。

## 逐条 verdict

| # | 声明（旧文出处） | 现在依据（文件:行 / 报告节） | 独立复核动作与结果 | verdict | 备注 |
|---|---|---|---|---|---|
| B1-2 | `SCTLR=0x00C5127F` 的位含义（M/A/C/I/V…）；m27a/m27b 的读法（v17 §5 B1 表行 2；m27b:44-46；m25 §6.1:103） | 固件 `0x020B4D28..0x020B4D44`（镜像；m27b:32-36 抓 r1）；QEMU v8.2.0 `target/arm/cpu.h`:1322-1383；m41 §4.1 | ①静态反汇编 `0x020B4B..`：先 `mrc c1,c0,0` 读旧 SCTLR 到 r1，再 `orr #0x1000`(bit12) / `orr #4`(bit2) / `bic #0x100`(bit8) / `orr #0x200`(bit9) / `orr #2`(bit1) / `orr #1`(bit0) / `mcr`；②逐位解码 0x00C5127F：M0=1 A1=1 C2=1 W3=1 P4=1 CP15BEN5=1 L6=1 B7=0 S8=0 R9=1 SW10=0 Z11=0 I12=1 V13=0 RR14=0 L4_15=0 DT16=1 HA17=0 IT18=1 WXN19=0 UWXN20=0 FI21=0 U22=1 XP23=1 VE24=0 EE25=0 L2_26=0 NMFI27=0 TRE28=0 AFE29=0 TE30=0；③算得旧 SCTLR 必须满足 `old & ~0x100 = 0x00C50078` 才得到写入值（`(0x00C50078 \| 0x1207) & ~0x100 = 0x00C5127F`）；④m27b 印的 M=1 A=1 C=1 V(13)=0 Z=0 I=1 与逐位解码一致 | **已实测+与规范一致** | 位名/位号无错；m27b 只印 6 位，**不完整**（未印 WXN=0/EE=0/TE=0/RR=0 等，见下表）。两个注意：bit9 在 QEMU 注释为「up to v6; RAZ in v7」而固件 OR 0x200，若 v7 真 RAZ 则实际存储位可能为 0（Unicorn 读回不可信，见下）；旧 SCTLR `0x00C50078` 为**算术反推**（未直接实测读回） |
| B1-3 | 第二核写 `DACR=0x5555FFFF`、`TTBR=0x40000000`、页表 16 KiB 拷贝（v17 §5 B1 表行 3；m25 §6.1-6.2:100-114；m41 §4.1） | 镜像 `0x020B4CD0..0x020B4D18`（TTBR/DACR）、`0x02020FF8..0x02021018`（拷贝+调用）、字面量 `0x020214F4/F8`、ROM 表 `0x020CC000`；m27b:53-89；m31c_result.json 的 L1 实测 | ①TTBR：`0x02021014 ldr r0,[pc,#0x4dc]`（PC=0x0202101C → 字面量 `0x020214F8=0x40000000`）→ `0x02021018 bl 0x020B4CD0` → `0x020B4CD0 mcr p15,0,r0,c2,c0,0`；②拷贝：`0x02020FF8 ldr r0,[pc,#0x4f4]`→`0x020214F4=0x020CC000`，`0x02020FFC ldr r1,[pc,#0x4f4]`→`0x020214F8=0x40000000`，`0x02021000 mov r2,#0x1000`，循环 `ldr r3,[r0],#4; str r3,[r1],#4; subs r2,#1; bne` ⇒ 0x1000×4 B = 16384 B = 16 KiB = 4096 个 L1 项（1 MiB 段覆盖 4 GiB）；③DACR：`0x020B4CD4 mov r1,#0` 后 16 条 `orr`：3,0xC,0x30,0xC0,0x300,0xC00,0x3000,0xC000,0x10000,0x40000,0x100000,0x400000,0x1000000,0x4000000,0x10000000,0x40000000，复算 OR=**0x5555FFFF**（dom0–7=0b11 manager，dom8–15=0b01 client），`0x020B4D18 mcr p15,0,r1,c3,c0,0`；④静态读 ROM `0x020CC000`：4096 字全非零，L1[0]=0x00000912、L1[1]=0x00100C12、L1[16]=0x01000C1E、L1[32]=0x02000C1A、L1[1024]=0x40000C1E、L1[3072]=0xC0000C12…；与 m31c_result.json 的 L1 实测（0x912/0x00100C12/0x01000C1E/0x02000C1A/0x40000C1E/0xC0000C12）逐项一致 | **已实测+与规范一致** | 旧 m25 §6.1「DACR=0xFFFFFFFF 全 client」已被 E54 更正（m25:104；实际 0xFFFFFFFF 才是全 manager）。本轮静态复算确认 0x5555FFFF。另：`m27c_ttbr_mode.py:15` 还列出 0x021518E4/0x02151914/0x02151A64/0x022F75A8 等其它 TTBR 写点，未逐个核对（不在第二核此路径上）→ 遗留 |
| B1-4 | prefetch abort 的 LR = 故障地址 + 4（E48 打印 `PC-00000040`，PC=0x3C）（v17 §5 B1 表行 4；m31_report:48,66；v16:212,227；保真度清单 F9/F1） | 镜像 0x3764 handler、`0x020B5278` formatter、串 `0x020B5320`；m31i_result.json / m31b_out.txt / m31d_out.txt；QEMU helper.c:10850-10859、10690；Linux entry-armv.S:1003-1005、868-880、982 | ①规范：QEMU v8.2.0 `EXCP_PREFETCH_ABORT` → `new_mode=ABT`, `addr=0x0c`, `mask=CPSR_A\|CPSR_I`, **`offset=4`**；`take_aarch32_exception` 执行 `regs[14]=regs[15]+offset`、`regs[15]=newpc`（helper.c:10633-10692）；对应 Data Abort `offset=8`（10860-10870）。Linux `vector_stub pabt, ABT_MODE, 4` 进入时 `sub lr,lr,#4` 还原故障 PC（entry-armv.S:878-879,1003-1005）；`vector_stub dabt, ABT_MODE, 8`（982）。②固件/模拟：m31i_result fault.pc=60=0x3C、cpsr=0x20000010；m31b_out 首次 pabt `pc=0x3C`；handler `0x3764 mov r0,lr; 0x3768 bl 0x0100F7F8` → `0x0100F7F8 b 0x020B5278`（m31g_out 反汇编）→ `0x020B5278 mov r1,r0`（r0=LR）、`add r0,pc,#0x9c`（PC=0x020B527C+8 → 0x020B5320 = "C Core Prefech Abort before PC-%08X!\n"）→ `b 0x02027610`；③故 0x3C+4=0x40，打印 `PC-00000040` 是 LR 值而非故障地址本身，与 ARM 模型一致；④m31i_result uart_text="C Core Prefech Abort before PC-00000040!.."、42 次 UART 半字写、loop=0x376C、post_ins=2227 | **已实测+与规范一致** | 「LR=故障+4 不是 +8」正是 pabt 与 dabt 的区别；文档写「打印 LR」正确，注意固件格式串标签写 `PC-` 是固件自己的拼写/标签，不是故障 PC |
| B1-5 | 异常投递：CPSR→abort 模式 0x17、SPSR=旧 CPSR、LR=pc+4、PC=0x0C、向量 0x0C→0x3764（v17 §5 B1 表行 5；m31_report:48；v16 §10.3:212；core2boot.py:257-289；m31i:83-107） | 镜像 init#00 源 `0x020D541C` len 0x3DC0 的 0x00..0x3C 字节；m31b_result.json `vector_table`/`vec_disasm`；m31i_result trace_first；core2boot.py:257-289；QEMU helper.c:10850-10859,10619-10697；Linux entry-armv.S:1003-1005 | ①向量表静态解码（ROM 源，与 m31b_result 运行时 dump 的 0x00..0x38 完全一致）：0x00..0x10 均为 `0xE59FF018 ldr pc,[pc,#0x18]`；0x14 `0xE1A00000`；0x18/0x1C `0xE59FF014`；字面量 0x20=0x02000000、0x24=0x3758、0x28=0x377C、0x2C=**0x3764**、0x30=0x3770、0x34=0x3640、0x38=0x3754；故取指 0x0C 时 PC=0x0C+8=0x14，+0x18=0x2C，`ldr pc,[pc,#0x18]` 取到 **0x3764** ✓；②E48 代码：`0x020B4D..` 前将 CPSR 写为 `(cpsr&~0x1F)\|0x17\|0xC0`，写 SPSR=cpsr，LR=(pc+4)，PC=0x0C；实测 m31i trace_first = `0x0c, 0x3764, 0x3768, 0x100f7f8, 0x20b5278, ...`；m31b_result 首次 intr `pc=0x3764, cpsr=0x200000D7, lr=0x40`（与旧 CPSR=0x20000010、mode=0x17 一致）；③对照 QEMU：`EXCP_PREFETCH_ABORT` → mode ABT(0x17)、vec 0x0C、mask=CPSR_A\|CPSR_I、offset=4；SPSR=old CPSR（10633）、mode 置位（10637）、IRQ/Abort 屏蔽（10649）、LR=pc+offset（10690）、PC=vector（10692）；④实测输出与停机（m31i/post_ins=2227、loop=0x376C、UART 42 写）成立 | **已实测+与规范一致** | 主体声明成立。**三处附带问题见下表 B1-5 附 1/2/3（其中附 1、附 2 为 E55 候选）**；另 SPSR 写入只做了代码核对，m31i/m31b JSON 未记录 SPSR_abt 回读（实测回读缺失，标注意） |
| B1-5 附 1 | （任务表述/常见简写）「0x0C 处的字是 0x3764」 | 镜像 `0x020D541C` 源 0x0C/0x2C 字；m31b_result.json `vector_table` | 静态读：字 `0x0C = 0xE59FF018`（指令 `ldr pc,[pc,#0x18]`）；`0x2C = 0x00003764`（字面量）。执行 0x0C 时 PC 基址=0x0C+8=0x14，+0x18=0x2C 才取到 0x3764 | **与规范一致**（结论对，表述需改） | 应写「0x0C: `ldr pc,[pc,#0x18]` → 字面量 0x2C = 0x3764」；不能写「0x0C 处存 0x3764」 |
| B1-5 附 2 | `m25_core1_report.md` §7.1 的向量表映射（旧文 m25:162-168：「0x00 reset→0x3758、0x08 svc→0x3764、0x0C pabt→0x3770、0x10 dabt→0x3640、0x18 irq→0x3754」） | 同上的静态 vector 表 + handler 0x3758/0x3764/0x3770/0x3640/0x3754 反汇编；m31_report:64-66（已更正 undef→0x3758/pabt→0x3764/dabt→0x3770）；v16:225-226 | 静态复算实际映射：0x00→0x02000000（reset）；0x04→0x3758（undef: `mov r0,lr; bl 0x0100F7F4`→b 0x020B526C→串 0x020B52F0「C Core Undefined Instruction…」）；0x08→0x377C（svc）；0x0C→0x3764（pabt）；0x10→0x3770（dabt: `mov r0,lr; bl 0x0100F7FC`→b 0x020B5284→串 0x020B5348「C Core Data Abort…」）；0x18→0x3640（IRQ）；0x1C→0x3754（FIQ: `subs pc,lr,#4`）；向量表写到 0x1C 共 8 项（含 0x14 保留 `mov r0,r0`）。m25 §7.1 的 5 行**逐一错位**（把字面量 0x24..0x38 误当成 0x00.. 的向量）；m31 §4/v16 §10.4 已改正其中三条但 m25 原文仍在 | **有错（E55 候选）** | **文档硬错**（不是模拟器行为错）：建议 root 在 `m25_core1_report.md` §7.1 加【E55 更正】块（历史文档不改原文），给正确 8 项表；m25 顶部现有 E54 块只覆盖 §6，应补 §7.1 |
| B1-5 附 3 | E48 投递写 CPSR=`0x200000D7`（`(cpsr&~0x1F)\|0x17\|0xC0`；core2boot.py:275,287-288；m31i:96；m31_report:48；v16:212；保真度清单 F1「按 ARM 语义投递 pabt」） | core2boot.py:275；QEMU v8.2.0 helper.c:10850-10859（pabt `mask=CPSR_A\|CPSR_I`, `offset=4`）、10633-10649（`spsr=cpsr`；`daif \|= mask`）、10690；m31i_result / m31d_out 实测 CPSR=0x200000D7 | QEMU 参考模型：从旧 CPSR=0x20000010 进入 pabt 后应为 `old&~0x1F` + mode 0x17 + **A=1(0x100)** + **I=1(0x80)**，**F 保持旧值 0** → **0x20000197**（E=0，J/IL 清 0，T=0 由 SCTLR.TE=0 决定）。E48 代码加 `0xC0`=I\|F、不加 A → 实测 0x200000D7：**F 多置 1、A 漏置 1**（与 QEMU 差 0x140 = 0x100+0x40）。处理器 0x3764 路径不读 A/F（只 `mov r0,lr`/`bl`/`b .`），故输出与停机不变 | **有错（E55 候选，低危）** | 建议：若按 ARM 语义对齐，CPSR 应 `(cpsr & ~0x1F) \| 0x17 \| 0x180`（保留旧 F、置 A、置 I；即 `\| 0x100 \| 0x80`）；或至少在保真度清单 F1 注明「A/F 位为简化：I=1、F=1、A=0」。注：ARM ARM DDI 0406C 原文本次未直接取得（web_search 401；raw GitHub 部分超时），此条以 QEMU v8.2.0 参考实现 + Linux 对照为准；若 root 能查 ARM ARM 表核实后定位为 E55。`secondcore.py:213-216` 的 `svc_entry="exc"` 同样用 `mode\|0xC0`，同一偏差（超出 B1-5 范围，附记） |

## 详细证据（每条 3–10 行；命令/输出/引用）

### B1-2 SCTLR=0x00C5127F

1. **现在值从哪来**：镜像 `0x020B4D28` `E1111F10 mrc p15,0,r1,c1,c0,0`（读旧 SCTLR）；`0x020B4D2C..0x020B4D40`：`orr r1,#0x1000`、`orr r1,#4`、`bic r1,#0x100`、`orr r1,#0x200`、`orr r1,#2`、`orr r1,#1`；`0x020B4D44` `EE011F10 mcr p15,0,r1,c1,c0,0`；`0x020B4D48` `bx lr`。
2. **算术**：`old = 0x00C50078` 时 `0x00C50078 \| 0x1207 = 0x00C5127F`（`& ~0x100` 对 bit8=0 无影响）。反推：由最终 `0x00C5127F` 去掉本段 OR 的 bits{0,1,2,9,12} 并置回 bit8 被清前的未知值 ⇒ `old & ~0x100 = 0x00C50078`；其中 bit3/4/6/16/18/22/23 全为 1，代码从未 OR 这些位 ⇒ 必须来自旧 SCTLR。m24_core1boot_report:169-170 记 0x02020104 `bic r0,#0x80`（清 bit7 B）说明旧值 bit7=0。
3. **实测值**：m27b:34-36 在 `0x020B4D44` 取 `r1`；m25:103 记「写进去的值 0x00C5127F」；m31e3/m41 也以 0x00C5127F 作固件同款值。**注意**：m31c_out `[A] SCTLR=0x00000000 M=0 V=0` 是 `uc.reg_read(UC_ARM_REG_C1_C0_2)` 在首次 SVC（0x020B4EC4，MMU 已开）时的回读，本机 Unicorn 2.1.4 该寄存器回读为 0，不可用于验证；m27b 取的是 `r1`（即将写入的值），不是回读。
4. **QEMU v8.2.0 `target/arm/cpu.h`:1322-1383 对照**（`SCTLR_M/A/C/W/P/CP15BEN/L/B/S/R/SW/Z/I/V/RR/L4/DT/HA/IT/WXN/UWXN/FI/U/XP/VE/EE/L2/NMFI/TRE/AFE/TE`）：

| bit | 0x00C5127F | QEMU v8.2.0 名称/注（cpu.h 行） | 含义（ARMv7-A） |
|---|---|---|---|
| 0 | 1 | `SCTLR_M` (1322) | MMU enable（M=1 开 MMU；m27a/m27b 正确） |
| 1 | 1 | `SCTLR_A` (1323) | Alignment check enable |
| 2 | 1 | `SCTLR_C` (1324) | Cache enable（data/unified） |
| 3 | 1 | `SCTLR_W` (1325)「up to v6; RAO in v7」 | v7 为 RAO（读作 1） |
| 4 | 1 | `SCTLR_P` (1328)「up to v5; RAO in v6 and v7」 | v7 为 RAO |
| 5 | 1 | `SCTLR_CP15BEN` (1332) | CP15 barrier enable（v7 起） |
| 6 | 1 | `SCTLR_L` (1333)「up to v5; RAO in v6 and v7」 | v7 为 RAO |
| 7 | 0 | `SCTLR_B` (1335)「up to v6; RAZ in v7」 | RAZ；m24 早期曾 bic bit7 |
| 8 | 0 | `SCTLR_S` (1337)「up to v6; RAZ in v7」 | RAZ；代码显式 bic 0x100 |
| 9 | 1 | `SCTLR_R` (1339)「up to v6; RAZ in v7」 | **旧位/存疑**：固件 OR 0x200；QEMU 注 v7 RAZ；实际是否存住本轮未验证（Unicorn 回读不可信） |
| 10 | 0 | `SCTLR_SW` (1342)「v7」 | v7 位（未置位） |
| 11 | 0 | `SCTLR_Z` (1344)「in v7, RES1 in v8」 | Branch prediction enable = 0（关） |
| 12 | 1 | `SCTLR_I` (1346) | I-cache enable = 1 |
| 13 | 0 | `SCTLR_V` (1347)「AArch32 only」 | V=0 → 低向量 0x00000000（m27b 的 V(13)=0 正确） |
| 14 | 0 | `SCTLR_RR` (1349)「up to v7」 | Round-robin 替换位 = 0 |
| 15 | 0 | `SCTLR_L4` (1351)「up to v6; RAZ in v7」 | RAZ |
| 16 | 1 | `SCTLR_DT` (1353)「up to ??, RAO in v6 and v7」 | RAO |
| 17 | 0 | `SCTLR_HA` (1355)「up to v7, RES0 in v8」 | 0 |
| 18 | 1 | `SCTLR_IT` (1357)「up to ??, RAO in v6 and v7」 | RAO |
| 19 | 0 | `SCTLR_WXN` (1359) | Write implies XN = 0（未开；m41 的 QEMU 对照也用 bit19） |
| 20 | 0 | `SCTLR_UWXN` (1361)「v7 onward, AArch32 only」 | 0 |
| 21 | 0 | `SCTLR_FI` (1363)「up to v7, v8 RES0」 | 0 |
| 22 | 1 | `SCTLR_U` (1365)「up to v6, RAO in v7」 | RAO（unaligned access 旧位） |
| 23 | 1 | `SCTLR_XP` (1367)「up to v6; v7 onward RAO」 | RAO |
| 24 | 0 | `SCTLR_VE` (1369)「up to v7」 | 0 |
| 25 | 0 | `SCTLR_EE` (1371) | Exception endianness=0（little） |
| 26 | 0 | `SCTLR_L2` (1372)「up to v6, RAZ in v7」 | RAZ |
| 27 | 0 | `SCTLR_NMFI` (1374)「up to v7, RAZ in v7VE and v8」 | 0 |
| 28 | 0 | `SCTLR_TRE` (1376) | TEX remap=0 |
| 29 | 0 | `SCTLR_AFE` (1378) | Access flag enable=0 |
| 30 | 0 | `SCTLR_TE` (1380)「AArch32 only」 | Thumb exception enable=0（异常入口进 ARM 态） |
| 31 | 0 | — | reserved |

5. **m27a/m27b 读法核对**：m27a:19-40 按 `(w&0x0F000000)==0x0E000000`、`(w>>8)&0xF==0xF`、`crn=(w>>16)&0xF`、`is_mcr=(w>>20)&1` 扫 MCR，标出 0x020B4D44 SCTLR 写、0x020B4CD0 TTBR 写；公式与编码核对无误（0xEE011F10：cond=E, 0111=mcr? `(w>>20)&1`=1 ✓, crn=1, rt=1, cp=15, opc2=0, crm=0）。m27b:44-46 用 bit0/1/2/13/11/12 分别解 M/A/C/V/Z/I，**位号与名称全对**；缺 WXN(19)、EE(25)、RR(14)、TE(30) 等位（职责是「M=1 表示开 MMU」的最小解码，不构成错）。
6. **结论**：位含义与规范一致；`SCTLR=0x00C5127F` 的 6 个被 m27b 打印的位可复核为 M=1 A=1 C=1 V=0 Z=0 I=1。遗留点：bit9 旧 R 位的 v7 行为（RAZ？）未在 ARM ARM 原文核对；旧 SCTLR=0x00C50078 为反推。

### B1-3 DACR / TTBR / 16 KiB 页表拷贝

1. **指令级证据（镜像静态反汇编，base 0x02000000）**：
   - `0x02020FF8 ldr r0,[pc,#0x4f4]` → 0x02021000+0x4f4 = `0x020214F4` → 值 **0x020CC000**（源）；`0x02020FFC ldr r1,[pc,#0x4f4]` → 0x02021004+0x4f4 = `0x020214F8` → 值 **0x40000000**（目标）；`0x02021000 mov r2,#0x1000`。
   - 循环 `0x02021004 ldr r3,[r0],#4` / `0x02021008 str r3,[r1],#4` / `0x0202100C subs r2,r2,#1` / `0x02021010 bne 0x02021004`。
   - `0x02021014 ldr r0,[pc,#0x4dc]` → 0x0202101C+0x4dc = `0x020214F8` → **0x40000000**；`0x02021018 bl 0x020B4CD0`（MMU 设置函数）；`0x02021024 b 0x020214FC`（C 启动继续里程碑）。
   - `0x020B4CD0 mcr p15,0,r0,c2,c0,0`（TTBR←r0=0x40000000）；`0x020B4CD4 mov r1,#0`；`0x020B4CD8..0x020B4D14` 16 条 `orr`；`0x020B4D18 mcr p15,0,r1,c3,c0,0`（DACR←0x5555FFFF）；`0x020B4D1C mov r1,#0`；`0x020B4D20 mcr p15,0,r1,c7,c7,0`（cache 失效）；`0x020B4D24 mcr p15,0,r1,c8,c7,0`（TLB 失效）；`0x020B4D28 mrc p15,0,r1,c1,c0,0`（读旧 SCTLR）→ … → `0x020B4D44 mcr p15,0,r1,c1,c0,0`（开 MMU）→ `bx lr`。
2. **DACR 逐条 OR 复算**：低 8 对全 `0b11` → bits[15:0]=0xFFFF → dom0..7=3=manager；高 8 对 `0b01` → bits[31:16]=0x5555 → dom8..15=1=client。与 m41 §4.1 一致，独立于旧报告。
3. **16 KiB 的来历**：r2=0x1000（4096 次）× 每次 4 B（`ldr/str` 寄存器字）= 16384 B = 16 KiB；4096 项 L1 × 1 MiB/段 = 4 GiB 虚拟空间。0x40000000 16 KiB 对齐（低 14 位 0），满足 short-descriptor 一级表基址要求。
4. **ROM 静态页表（镜像文件偏移 0xCC000 = VA 0x020CC000）**：4096 项全非零；样例 L1[0]=0x00000912（VA 0..1MB：PA 0，AP=2 URO_SRW，XN=1，dom8 client）；L1[1]=0x00100C12（ITCM 1MB：AP=3 XN=1 dom0）；L1[16]=0x01000C1E（代码 SRAM：C=1 B=1）；L1[32]=0x02000C1A（ROM：C=1 B=0）；L1[1024]=0x40000C1E（DRAM）；L1[3072]=0xC0000C12（共享 SRAM）等。m31c_result.json 的运行时 L1 dump 为 0x912 / 0x00100C12 / 0x01000C1E / 0x02000C1A / 0x02100C1A / 0x10000C12 / 0x10100C12 / 0x40000C1E / 0xC0000C12，逐项吻合（m31c 另打印了 0x021、0x100、0x101 等段）。
5. **旧 m27b 的 TTBR 捕获**：m27b:32-33 在 0x020B4CD0 读 r0；m27b:47-54 用 `l1 = ttbr & 0xFFFFC000` 解表；与上文 0x02021014 的字面量来源一致。m27b 未说明 0x40000000 从哪条指令来，本轮补上：**同一个字面量 0x020214F8 既作拷贝目标也作 TTBR**。
6. **校验**：core2boot.py:266-271,325-333 在打 XN 补丁前比较 `mem[0x020CC000..+0x4000] == mem[0x40000000..+0x4000]`（fatal_exec / svc firmware 都用补丁前结果）；本轮未重跑该比较（避免重仿真），静态字节+运行时表反证已足够。

### B1-4 prefetch abort 的 LR=故障+4

1. **规范/参考实现**：QEMU v8.2.0 `target/arm/helper.c`:10850-10859：`case EXCP_PREFETCH_ABORT: new_mode=ARM_CPU_MODE_ABT; addr=0x0c; mask=CPSR_A\|CPSR_I; offset=4;`；`:10690` `env->regs[14] = env->regs[15] + offset;`；`:10692` `env->regs[15] = newpc;`。同文件 10860-10870：`EXCP_DATA_ABORT` `offset=8`。Linux `arch/arm/kernel/entry-armv.S`:1003-1005 注释「Enter in ABT mode, spsr = USR CPSR, lr = USR PC」+ `vector_stub pabt, ABT_MODE, 4`；868-880 macro 里 `sub lr, lr, #\correction`（correction=4）；982 `vector_stub dabt, ABT_MODE, 8`。即硬件保存的 LR_pabt = 故障（未取到）指令地址 + 4，Linux 减 4 还原故障 PC。
2. **固件侧**：`0x0100F3A8 b 0x3C`（m25_report:20-23）；取指 0x3C 触发 pabt，Unicorn 报 intno=3、pc=0x3C、cpsr=0x20000010（m31b_out `fault ... pc=0x0000003C cpsr=0x20000010`；m31i_result.json `fault.pc=60`、`cpsr=536870928`）。
3. **投递与打印链**：E48 在 `on_intr` 写 `LR=(pc+4)=0x40`、PC=0x0C；`0x0C ldr pc,[pc,#0x18]`→0x3764；`0x3764 mov r0,lr`（r0=0x40）；`0x3768 bl 0x0100F7F8`（stub `b 0x020B5278`）；`0x020B5278 mov r1,r0`；`0x020B527C add r0,pc,#0x9c`→0x020B5320；`0x020B5280 b 0x02027610`（格式输出）；串 0x020B5320=`C Core Prefech Abort before PC-%08X!\n`。实测 UART 还原文本 `C Core Prefech Abort before PC-00000040!..`（m31i_result；42 个半字写；`..` 为 CR/LF 非可打印替换）。
4. **为什么不是 +8**：+8 是 Data Abort 的保存规则（QEMU helper.c:10869；Linux entry-armv.S:982）。pabt 是取指失败（同步、精确，故障指令未执行），+4 指向故障指令之后；固件把 LR（=0x40）当作参数打印，标签却是 `PC-`，所以输出 `PC-00000040` 是固件标签/值口径，不是「故障 PC=0x40」。E48 文档「打印 LR = 故障地址 + 4 = 0x40」正确。

### B1-5 异常投递与向量表

1. **向量表实读**（静态：镜像 0x020D541C 起的 init#00 拷贝源，长度 0x3DC0；运行时：m31b_result.json `vector_table` 0x00..0x38 完全一致）：

| 向量地址 | 指令字 | 反汇编 | 字面量地址（PC=addr+8） | 字面量值 | 实际目标/处理 |
|---|---|---|---|---|---|
| 0x00 | 0xE59FF018 | `ldr pc,[pc,#0x18]` | 0x00+8+0x18=0x20 | 0x02000000 | reset → 0x02000000 |
| 0x04 | 0xE59FF018 | `ldr pc,[pc,#0x18]` | 0x24 | 0x00003758 | Undef：`mov r0,lr; bl 0x0100F7F4`→b 0x020B526C→串 0x020B52F0「…Undefined Instruction before PC-%08X!」 |
| 0x08 | 0xE59FF018 | `ldr pc,[pc,#0x18]` | 0x28 | 0x0000377C | SVC 入口（m33/m34 已证） |
| 0x0C | 0xE59FF018 | `ldr pc,[pc,#0x18]` | 0x2C | **0x00003764** | **Prefetch Abort**：`mov r0,lr; bl 0x0100F7F8`→b 0x020B5278→串 0x020B5320「C Core Prefech Abort before PC-%08X!」 |
| 0x10 | 0xE59FF018 | `ldr pc,[pc,#0x18]` | 0x30 | 0x00003770 | Data Abort：`mov r0,lr; bl 0x0100F7FC`→b 0x020B5284→串 0x020B5348「…Data Abort before PC-%08X!」 |
| 0x14 | 0xE1A00000 | `mov r0,r0` | — | — | 保留 |
| 0x18 | 0xE59FF014 | `ldr pc,[pc,#0x14]` | 0x18+8+0x14=0x34 | 0x00003640 | IRQ |
| 0x1C | 0xE59FF014 | `ldr pc,[pc,#0x14]` | 0x38 | 0x00003754 | FIQ：`subs pc,lr,#4`（m25:168；静态 0x3754=E25EF004） |

2. **E48 投递代码**（`k3ii/host/core2boot.py`:257-289）：`intno==3` 首次 → 补丁 `L1[0] &= ~0x10`（0x912→0x902）；`UART_READY=0x04`；`CPSR=(cpsr&~0x1F)\|0x17\|0xC0`；`SPSR=cpsr`；`LR=(pc+4)`；`PC=0x0C`。实测（m31i_result / m31d_out / m31b_result）：`fault.pc=60(0x3C)`、`cpsr_old=0x20000010`；首个 post-delivery 轨迹 `[0x0c, 0x3764, 0x3768, 0x100f7f8, 0x20b5278, ...]`；m31d_out 在 0x3764 处 CPSR=0x17（0x200000D7）；m31b_result intr 第二条 `pc=0x3764, cpsr=0x200000D7, lr=0x40`。
3. **对照 QEMU**：`EXCP_PREFETCH_ABORT` → mode ABT 0x17、向量 offset 0x0C、`mask=CPSR_A\|CPSR_I`、`offset=4`（helper.c:10850-10859）；`take_aarch32_exception`：`env->spsr=cpsr_read(env)`（10633）、`uncached_cpsr=(old&~CPSR_M)\|new_mode`（10637）、`daif \|= mask`（10649）、`regs[14]=regs[15]+offset`（10690）、`regs[15]=newpc`（10692）。据此旧 CPSR=0x20000010 时新 CPSR 应为 0x20000197（A=1,I=1,F=0,T=0,ARM,mode=0x17）；E48 实写 0x200000D7（A=0,I=1,F=1）→ 附 3 的偏差。
4. **SPSR**：E48 代码 `u.reg_write(UC_ARM_REG_SPSR, cpsr)`（core2boot.py:276-279；m31i:97-100；m31d:102-105）在 try/except 内；m31b/m31i 的 JSON 未存 SPSR_abt 回读值；m31d_out 亦无。故「SPSR=旧 CPSR」目前是代码级核对+与 QEMU 10633 语义一致，**无本轮实测回读**。
5. **附 2（m25 §7.1）证据**：`m25_core1_report.md`:162-168 表把 0x00→0x3758、0x08→0x3764、0x0C→0x3770、0x10→0x3640、0x18→0x3754；而静态表与 m31b_result 的 `vector_table`/`vec_disasm` 显示 0x24→0x3758、0x28→0x377C、0x2C→0x3764、0x30→0x3770、0x34→0x3640、0x38→0x3754，且各自 handler 的 `bl` 目标和格式串（0x020B526C/5278/5284 → 0x020B52F0/5320/5348）与 undef/pabt/dabt 对应。m25 表 5 行全部错位；m31_report:64-66 与 v16:225-226 已给出正确的三条，但未回补 m25。
6. **附 3（CPSR A/F）证据**：core2boot.py:275 `(cpsr & ~0x1F) | 0x17 | 0xC0`；0xC0=bits7(I)+6(F)；bit8(A=0x100) 未被置；m31i/m31d/m31b 实测新 CPSR=0x200000D7。QEMU helper.c:10857 `mask = CPSR_A | CPSR_I`；10649 `env->daif |= mask`（DAIF: D=0x200,A=0x100,I=0x80,F=0x40）→ pabt 应 A=1、I=1、F 保持旧值 0。Linux entry-armv.S 的 vector_stub 也在 SPSR/mode 里保留 F=旧值（它只改 `\mode ^ SVC_MODE` 与 ISETSTATE，不清 A/F；见 893-895）。E48 的处理不影响 handler 输出，但属于「按 ARM 语义投递」的细节失真。

### 外部依据（本次 web_fetch 实际取到；web_search 本次 401 不可用）

| 来源 | 取到的位置/行 | 用途 |
|---|---|---|
| Linux `arch/arm/include/asm/pgtable-2level-hwdef.h`（master）<br>https://raw.githubusercontent.com/torvalds/linux/master/arch/arm/include/asm/pgtable-2level-hwdef.h | :22 PMD_DOMAIN(x)=x<<5；:31 PMD_SECT_XN=1<<4；:32 AP_WRITE=1<<10；:33 AP_READ=1<<11；:35 APX=1<<15；:68-75 PTE_EXT_XN/AP0/AP1 及 UNO_SRW/URO_SRW/URW_SRW | 短描述符 AP/XN/domain 位号（E54 复核亦用） |
| QEMU v8.2.0 `target/arm/ptw.c` `get_phys_addr_v6`<br>https://raw.githubusercontent.com/qemu/qemu/v8.2.0/target/arm/ptw.c | :1081-1082 type；:1091 domain=(desc>>5)&0xf；:1101-1105 domain_prot 0/2 fault；:1119 ap=((desc>>10)&3)\|((desc>>13)&4)；:1120 xn=desc&(1<<4)；:1157-1158 manager→R\|W\|EXEC；:1163-1165 xn&&fetch→fault；:1182-1184 !xn 才加 PAGE_EXEC；:1185-1189 权限检查 | AP/XN/domain 语义与 m41 一致；支持 B1-2/B1-3（AP=2=URO_SRW，xn=bit4，dom=bits[8:5]） |
| QEMU v8.2.0 `target/arm/cpu.h`<br>https://raw.githubusercontent.com/qemu/qemu/v8.2.0/target/arm/cpu.h | :1322-1383 `SCTLR_*` 位定义（M/A/C/W/P/CP15BEN/L/B/S/R/SW/Z/I/V/RR/L4/DT/HA/IT/WXN/UWXN/FI/U/XP/VE/EE/L2/NMFI/TRE/AFE/TE） | B1-2 逐位解码表 |
| QEMU v8.2.0 `target/arm/helper.c`（jsdelivr 镜像，v8.2.0 tag）<br>https://cdn.jsdelivr.net/gh/qemu/qemu@v8.2.0/target/arm/helper.c | :10841-10859（SWI offset=0；PREFETCH_ABORT mode=ABT, addr=0x0c, mask=A\|I, offset=4）；:10860-10870（DATA_ABORT offset=8）；:10619-10697 `take_aarch32_exception`（:10633 spsr=cpsr_read；:10637 mode；:10648 清 IL/J；:10649 daif\|=mask；:10690 regs[14]=regs[15]+offset；:10692 regs[15]=newpc）；:10946-10956 向量地址：SCTLR.V→0xFFFF0000，否则 addr+VBAR | B1-4 的 +4、B1-5 的模式/SPSR/LR/PC/A/F 对照 |
| Linux `arch/arm/kernel/entry-armv.S`（master，jsdelivr 镜像）<br>https://cdn.jsdelivr.net/gh/torvalds/linux@master/arch/arm/kernel/entry-armv.S | :868-880 `vector_stub` 宏（`.if \correction; sub lr,lr,#\correction`）；:893-895 仅改 mode/ISETSTATE；:982 `vector_stub dabt, ABT_MODE, 8`；:1003-1005 注释「Enter in ABT mode, spsr = USR CPSR, lr = USR PC」+ `vector_stub pabt, ABT_MODE, 4` | B1-4/B1-5 的另一参考实现（pabt 保存 LR=故障+4，dabt=+8） |

> 说明：ARM ARM DDI 0406C 原文本次未能直接取得（web_search 端点 401；部分 raw.githubusercontent 请求超时，部分改走 jsdelivr 成功）。表中「按 ARM 语义」的位名/异常入口语义以 Linux+QEMU v8.2.0 参考实现为可复核依据；QEMU/Linux 与 ARM ARM 条款的逐字对应未在本轮做，涉及规范条文原文处已用「参考实现」措辞。

## 待 root 处理 / E55 候选 / 遗留

### E55 候选（本文件只给证据与建议，未改任何代码/文档）

1. **E55-A（文档，确定）— `m25_core1_report.md` §7.1:162-168 向量映射表整表错位（§7.1 起于 :160）**：
   - 错在哪：5 行把向量地址与 handler/字面量错配（0x00→0x3758、0x08→0x3764、0x0C→0x3770、0x10→0x3640、0x18→0x3754），且漏 0x04 undef / 0x1C FIQ、写「写入 0x0..0x18」（实际到 0x1C）。
   - 正确：0x00→0x02000000(reset)；0x04→0x3758(undef)；0x08→0x377C(svc)；0x0C→0x3764(pabt)；0x10→0x3770(dabt)；0x18→0x3640(IRQ)；0x1C→0x3754(FIQ)；0x14 保留。证据：init#00 源 `0x020D541C` 静态字 + m31b_result `vector_table`；m31_report:64-66、v16:225-226 已确认 undef/pabt/dabt 三条。
   - 建议：在 m25 §7.1 加【E55 更正】块（历史文档保留原文，与 m25 现有 E54 块并列并补进顶部说明）；check 一下 `docs` 中是否还有抄了这 5 行旧映射的地方。
2. **E55-B（代码/低危，待 ARM ARM 原文终判）— E48 `on_intr` 的 CPSR 掩码 A/F 位**：
   - 错在哪：`core2boot.py:275` 用 `| 0x17 | 0xC0` 生成 0x200000D7（实测）；相对 QEMU v8.2.0 pabt 入口（helper.c:10857 `mask=A|I`、:10649 `daif|=mask`、保持旧 F）：应为 A=1、I=1、F=0 → 0x20000197。即 F 多置 1（0x40）、A 漏置 1（0x100）。
   - 证据：QEMU helper.c:10850-10859、10619-10697；m31i_result/m31b_result/m31d_out 实测 0x200000D7；Linux entry-armv.S:893-895 不清 A/F。ARM ARM 原文未取到 → 以 QEMU 参考实现为准，标「候选」。
   - 影响：0x3764 handler 不读 A/F，输出（`PC-00000040`）、2,227 条执行、0x376C 停机均不变；仅异常帧保真度细节。
   - 建议：若要「按 ARM 语义投递」严格成立，CPSR 写成 `(cpsr & ~0x1F) | 0x17 | 0x180`（=mode 0x17 + A + I，保留旧 F；本例结果 0x20000197）；并同步测试/报告/清单 F1 的 CPSR 值；`secondcore.py:213-216` 的 `svc_entry="exc"` 同类掩码一并评估（但那是仅用于诊断的 exc 模式，SVC/undef 的 mask 又不同，需按异常类型区分）。若 root 决定不改代码，则至少在 `保真度清单` F1 注明「A/F 位简化」。

### 非 E55 的表述/口径更正（建议修正文字，不改结论）

- 「0x0C 处的字是 0x3764」应改为「0x0C 处 = `E59FF018 ldr pc,[pc,#0x18]`；PC 相对取字面量 0x2C = 0x3764」。
- B1-2：m27b 只印 M/A/C/V/Z/I 六位，不完整但不影响「M=1 开 MMU、V=0 低向量」；逐位全表见本文件 B1-2 §4。
- B1-2：`SCTLR=0x00C5127F` 是 r1 写入值（m27b 抓 r1），不是 CPU 回读值；本机 Unicorn 2.1.4 `UC_ARM_REG_C1_C0_2` 回读为 0（m31c_out `[A] SCTLR=0x00000000`），不得用该回读否定写入值。

### 遗留 / 未验证（本轮明确标出）

- SPSR_abt 写入值「=旧 CPSR」仅有代码核对与 QEMU 对照，缺实测回读（m31i/m31b/m31d JSON 未记录 SPSR）；标「代码核对，未实测回读」。
- 旧 SCTLR 读回（0x020B4D28 `mrc` 得到的值）：未直接实测；由写入值 0x00C5127F 与 `0x020B4D2C-40` 的 OR/BIC 序列算术反推 `old & ~0x100 = 0x00C50078`（【推断】）。
- SCTLR bit9（R，QEMU 注 v7 RAZ）固件 OR 0x200 后真实存储/回读是否为 1：未验证（Unicorn 回读不可信）。
- ARM ARM DDI 0406C 原文条款（SCTLR 表、异常入口 B1.8.x、短描述符 AP 表）：本次未直接取得原文，以 Linux master / QEMU v8.2.0 参考实现 + 在线镜像 URL 行号作依据；E55-B 的 A/F 结论在取得 ARM ARM 原文后复核一次即可定案。
- `m27c_ttbr_mode.py:15` 列出的其它 TTBR 写点（0x021518E4/0x02151914/0x02151A64/0x022F75A8）未逐条反汇编核对（不在第二核已走路径；只影响「全镜像 TTBR 写点清单」完整性）。
- `m27b_pagetable.py` 的直接输出文件未在 `_analysis` 找到；本轮以静态表 + m31c_result 的运行时 L1 实测替代其输出。

### 复现（轻量、只读）

- 静态反汇编/字面量/表：`python -X utf8 -c` 读 `_analysis/p0_image.bin`（base 0x02000000）capstone 解 `0x020B4C90..0x020B4D58`、`0x02020F70..0x02021050`、`0x020D541C..+0x40`；偏移 0xCC000 读 4096 字。
- 位/和复算：`sum(OR)` of `[3,0xc,0x30,0xc0,0x300,0xc00,0x3000,0xc000,0x10000,0x40000,0x100000,0x400000,0x1000000,0x4000000,0x10000000,0x40000000]` = `0x5555FFFF`；`(0x00C50078|0x1207)&~0x100 = 0x00C5127F`。
- 实测 JSON：`_analysis/m31i_result.json`（fault/uart_text/loop/patched）；`_analysis/m31b_result.json`（vector_table/vec_disasm/intr 序列）；`_analysis/m31c_result.json`（L1 dump）；`_analysis/m31d_out.txt`、`m31b_out.txt`、`m31i_out.txt`（UTF-16 文本）。
