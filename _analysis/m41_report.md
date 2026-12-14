# ARMv7 权限语义审计与更正（E54）：AP=2 不是「仅特权」，0x3C 只由 XN 挡，模拟器 AP 判定是对的

> 分析时间：**2026-12-15 02:08–02:50**（本机时钟，Asia/Shanghai）｜基线：`300d1a5`（工作树干净）
> 脚本：`_analysis/m41_armv7_perms.py`（A 合成矩阵 + B 真固件第二核；本次实测约 21 s）
> 状态：**证据已成立**。文档 / 代码 / 测试的同步列入 [v17.0 计划](docs/PENTAX-K3II-自主长程计划-v17.0-2026-12-15.md) 第 1 小时；
> 在同步完成前，**本报告是唯一更正版**（旧文档里的「AP=2 仅特权 / 真机两条都阻止 / 只看 XN / 边界 15」均以本报告为准）。

---

## 0. 一句话

E37–E39 与 E53 对 ARMv7 页表权限的读法是错的：

1. `0x00000912` 的 **AP=2 是「用户只读 / 特权读写」**（URO_SRW），**不是「仅特权」**；「仅特权」是 AP=1（UNO_SRW）。
2. `0x3C` 取指失败**只由 XN=1** 造成 —— 它落在 **domain 8 = client**；AP=2 在 User 模式下本来就不挡取指。
3. Unicorn / 本模拟器**同时判 AP 与 XN**：AP=1 + XN=0 在 User 模式下同样被拒（`0x502` → pabt@0x3C）；
   所谓「模拟器只看 XN」只是因为旧矩阵没测 AP=1、且把 AP=2 误当成「仅特权」。
4. 所以：「真机两条都阻止」「清 XN 顺带放松 AP」「诚实边界第 15 条」**全部作废**；真机与模拟器在这里**行为一致**。
5. 顺带更正：固件写的 **DACR = 0x5555FFFF**（domain 0–7 = manager，domain 8–15 = client），
   **不是** `0xFFFFFFFF`（全 client 是误读；`0xFFFFFFFF` 其实是**全 manager**）。
   其它段（ITCM/SRAM/ROM/DRAM）是 domain 0 manager ⇒ 描述符里的 XN=1/AP 被跳过，所以 MMU 开之后 ROM 仍可执行 ——
   这是**符合 ARM 语义的**，不是 TLB 假象。

---

## 1. 权威依据（ARMv7 short-descriptor）

| 来源 | 内容 |
|---|---|
| Linux `arch/arm/include/asm/pgtable-2level-hwdef.h` | `PMD_SECT_XN = 1<<4`；`PMD_SECT_AP_WRITE = 1<<10`；`PMD_SECT_AP_READ = 1<<11`；`PMD_SECT_APX = 1<<15`；`PTE_EXT_AP0 = 1<<4 → UNO_SRW`；`PTE_EXT_AP1 = 2<<4 → URO_SRW`；两者 → `URW_SRW` |
| QEMU `target/arm/ptw.c` `get_phys_addr_v6()`（v8.2 下载核对） | section：`ap = ((desc>>10)&3) \| ((desc>>13)&4)`，`xn = desc & (1<<4)`；`if (xn && access_type == MMU_INST_FETCH) fault`；`if (prot && !xn) prot |= PAGE_EXEC`；**`if (domain_prot == 3) prot = READ\|WRITE\|EXEC`（manager 跳过权限）**；`domain_prot = (dacr >> (domain*2)) & 3`，0/2 = fault |
| DACR 2-bit 编码 | `00` no access；`01` client；`10` reserved；`11` **manager** |

因此 AP 编码（bits[11:10]，APX=bit15=0）为：

| AP 值 | 名称 | 特权 | 用户 | 取指（XN=0 时） |
|---|---|---|---|---|
| 1 | UNO_SRW | RW | 无 | 特权 OK；**User 拒** |
| 2 | URO_SRW | RW | **只读** | 特权 OK；**User OK** |
| 3 | URW_SRW | RW | RW | 都 OK |
| 任意 | — | — | — | **XN=1 ⇒ 任何模式都拒** |

（以上是 Linux hwdef 与 QEMU 实现的一致读法；本机 Unicorn 2.1.4 的实测与之一致，见 §2。）

---

## 2. 实测 A：合成 Unicorn 矩阵（`m41_armv7_perms.py` Part A）

做法：最小环境（VA 0 → PA 0 的 1MB 段，代码桥在 0x20000000 用 dom0/AP3/XN0）；
按固件同款 SCTLR=0x00C5127F / TTBR=0x40000000 开 MMU，然后分别以特权和 User 模式去取指 0x0。

### 2.1 DACR = 0x5555FFFF（固件同款：dom0–7 manager，dom8–15 client）

| domain | 模式 | AP=1 | AP=2 | AP=3 |
|---|---|---|---|---|
| dom0（manager） | 特权 | XN0:OK / XN1:OK | XN0:OK / XN1:OK | XN0:OK / XN1:OK |
| dom0（manager） | User | XN0:OK / XN1:OK | XN0:OK / XN1:OK | XN0:OK / XN1:OK |
| dom8（client） | 特权 | XN0:OK / **XN1:FAULT** | XN0:OK / **XN1:FAULT** | XN0:OK / **XN1:FAULT** |
| dom8（client） | User | **XN0:FAULT** / XN1:FAULT | **XN0:OK** / XN1:FAULT | **XN0:OK** / XN1:FAULT |

### 2.2 DACR = 0xFFFFFFFF（m31e 旧假设；实际是**全 manager**）

| domain | 模式 | AP=1 | AP=2 | AP=3 |
|---|---|---|---|---|
| dom0 / dom8 | 特权 / User | XN0:OK / XN1:OK | XN0:OK / XN1:OK | XN0:OK / XN1:OK |

⇒ **全 manager 时权限位全部被跳过**。为什么 m31e 的合成探针「什么都放行」：它写的 DACR 是 `mvn r0,#0` = 0xFFFFFFFF = 全 manager
（且 m31e 把 0x712/0x702 标成 dom0，实际 (0x712>>5)&0xF = 8）。**m31e 的结论不可作为证据**（旧脚本保留，但不得再引用）。

---

## 3. 实测 B：真固件第二核（470,000 条预算，改 L1[0]）

脚本同文件 Part B；原样 `L1[0]=0x00000912`（dom8 / AP=2 / XN=1）；在 0x020B4D48（SCTLR 写之后）改描述符；
看第 418,334 条 User 模式 `b 0x3C` 是否被执行。

| 变体 | L1[0] | AP | XN | domain | 结果 |
|---|---|---|---|---|---|
| AP1 XN0 dom8 | `0x00000502` | 1（仅特权） | 0 | 8 client | **pabt @0x3C**（ins=418,334，CPSR=0x20000010 User） |
| AP2 XN0 dom8 | `0x00000902` | 2（用户只读） | 0 | 8 client | **0x3C 执行**；470,000 条跑满、无异常；末 PC=0x020B25E8、User |
| AP2 XN1 dom8（原样） | `0x00000912` | 2 | **1** | 8 client | **pabt @0x3C**（ins=418,334） |
| AP3 XN1 dom8 | `0x00000D12` | 3（全权） | **1** | 8 client | **pabt @0x3C**（ins=418,334） |
| AP0 XN1 dom0 | `0x00000012` | 0（无访问） | 1 | 0 **manager** | **0x3C 执行**（manager 跳过权限）；470,000 条跑满、末 PC=0x020B25E8 |

⇒ 真核上同样：**AP 参与判定**（AP=1 User 被拒）；**XN=1 在 client 域阻断一切取指**；**AP=2 不挡 User 取指**；
**domain 换 manager 后 AP=0/XN=1 也放行**。

---

## 4. 固件页表 / DACR 解码（实测与静态一致）

### 4.1 DACR = 0x5555FFFF

`0x020B4CD4..0x020B4D18` 用一串 `orr` 构造 `r1`：`3|0xC|0x30|0xC0|0x300|0xC00|0x3000|0xC000|0x10000|0x40000|0x100000|0x400000|0x1000000|0x4000000|0x10000000|0x40000000` = **0x5555FFFF**，
再 `mcr p15,0,r1,c3,c0,0`。低 16 位 `0xFFFF` ⇒ domain 0–7 全 `0b11` = **manager**；高 16 位 `0x5555` ⇒ domain 8–15 全 `0b01` = **client**。

### 4.2 页表项（`m27b_pagetable.py` 实测值）

| VA | 描述符 | 解码 | 权限实际效果 |
|---|---|---|---|
| `0x0–0xFFFFF` | `0x00000912` | sec PA=0，**AP=2 URO_SRW，XN=1，dom=8（client）** | 特权：RW、不可取指；User：只读、不可取指 |
| `0x00100000` ITCM | `0x00100C12` | sec PA=0x00100000，AP=3，XN=1，**dom=0（manager）** | 跳过权限 ⇒ 可读写可取指 |
| `0x01000000` SRAM | `0x01000C1E` | sec，AP=3，XN=1，dom=0（manager） | 同上 |
| `0x02000000` ROM | `0x02000C1A` | sec，AP=3，XN=1，dom=0（manager） | 同上 |
| `0x40000000` DRAM | `0x4000C12` | sec，AP=3，XN=1，dom=0（manager） | 同上 |

**为什么 MMU 开之后 ROM 还能跑**：ROM 段是 **domain 0 manager**，manager 域跳过 AP/XN 检查（§2.1；Part B 末行再证）——
不是「TLB 没刷新」或「XN 没生效」。低 1MB 是唯一落在 client 域（dom8）的段，所以只有它受 AP/XN 约束。

---

## 5. 更正清单（旧说法 → 新说法；文档同步在 v17.0 第 1 小时执行）

| # | 旧说法（出处） | 实测 / 新说法 |
|---|---|---|
| 1 | 「低端 1MB 是 AP=2（仅特权）」（E37–E39；v16 §1/§5/§7.7 注；入口 §9.1/§10.9；缺失总表；m25 报告 §6.2/§6.3/§6.5/§6.6） | **AP=2 = 用户只读 / 特权读写**；描述符 `0x912` = dom8(client) + AP=2 + XN=1。旧说的「AP=2 仅特权」应改为「AP=2 用户只读」；「仅特权」是 AP=1 |
| 2 | 「DACR 设成 0xFFFFFFFF（全 client）」（m25 报告 §6.1） | 实际写入 **0x5555FFFF**：dom0–7 manager、dom8–15 client；`0xFFFFFFFF` 是**全 manager**，不是全 client |
| 3 | 「模拟器对取指只看 XN」（E53 §14.1/§14.2；入口 §10.9；推进记录 §31.6.7；m36 报告） | **错**。Unicorn 同时判 AP/XN/domain：AP=1+XN=0 在 User 下被拒（`0x502`）；AP=2+XN=0 放行（`0x902`）；AP=3+XN=1 被拒（`0xD12`）；manager 域全放行（`0x012`）；client 域 XN=1 全拒 |
| 4 | 「真机 XN=0 时 AP=2 仍拒绝 User 取指 / 真机两条都阻止」（E53 §14.2；v16 §7.7 注；缺失总表 E53 行） | **错**。AP=2 允许 User 只读（含取指）；真机在 XN=0 时同样放行 0x3C；**唯一阻塞是 XN=1**。真机会 fault 的结论不变（因为 XN=1） |
| 5 | 「清 XN 后模拟器允许 User 取 AP=2 页（真机不允许）→ 边界第 15 条 / 顺带放松 AP」（v16 §14.3、§15.6 第 15 条；入口 §10.9；m36 报告；核心代码注释） | **作废**。`0x912→0x902` 只改 XN；AP 仍是 2；模拟器与真机都允许 User 取 AP=2+XN=0 页。清 XN 是**单一 XN 改动**，不涉及 AP；宿主辅助仍须显式标注（改的是固件权限位） |
| 6 | m31d 变体表写 `0x712/0x702 = AP=2 XN=1/0 dom0`（m31d 脚本注释；v16 §10.2 表） | 实际 `(0x712>>10)&3 = 1`、`(0x712>>5)&0xF = 8`：是 **AP=1 XN=1/0 dom8**，不是 dom0。结论「XN 是唯一开关」仍成立（在 client dom8 下），但该两行不是 domain 对照；domain 对照见 §2/§3 |
| 7 | m31e 合成探针（`_analysis/m31e_uc_mmu_probe.py`）用 DACR=0xFFFFFFFF 且称「全 client」 | 0xFFFFFFFF = **全 manager**，矩阵全部放行，不具判别力；**不得再引用为证据** |
| 8 | `--core2` / `--core2-fatal` / `--core2-svc-fw` 输出与注释里的「AP=2 也挡 / 真机两条都阻止 / 顺带放松 AP」 | 改为：「0x912 = dom8(client) AP=2(用户只读) XN=1；唯一阻塞 XN=1；清 XN 是单一权限位改动（不改 AP）；真机同样会因 XN=1 fault；MMU 开后低 1MB 向量区 XN=1 ⇒ 真机异常会双重故障锁死（边界 10 仍成立）」 |

**不受影响 / 仍然成立的结论**：

- 「真机在 0x3C 也会 prefetch abort」——**成立**（XN=1 在 client 域，任何模式都拒取指）；
- 「真机 MMU 开后低 1MB 向量区（0x0C / 0x3764）XN=1，异常取向量会 permission fault → 双重故障锁死」——**成立**（边界 10 保留）；
- 「E48 清 XN 后可执行固件 pabt 处理器」「E52 清 XN 后可走固件 SVC 向量」——**成立**；两处仍是显式宿主辅助（改运行期内存），且 E48 的第二处（UART TX-ready）、E52 的第二处（CP15 c7 完成语义）不变；
- 「E53 的模拟器侧阻塞是 XN」——**这半句成立**；错的是「只看 XN」「真机两条都阻止」「边界 15」；
- 边界 14（cache 维护时序不等价）仍成立；边界 10 仍成立；边界 15 作废（改记更正）。

---

## 6. 未决 / 留给审计线

1. 本报告把「真机语义」对齐到 Linux hwdef + QEMU 实现 + Unicorn 实测；未在真机上验证（真机行为按 ARMv7 规范读法）。
2. 其他「真机语义」声明（异常帧、LR 偏移、SVC 向量、cache 维护等待、SCTLR 位解码等）尚未逐条核对，列入 v17.0 **G4 语义审计**。
3. m31e/m31d 旧脚本保留（不删历史证据），但已在报告与注释中标注更正；文档同步时给 m31d 注释与 m36/m25 报告加【E54 更正】块。

---

## 7. 复现

```powershell
$PY = 'C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe'
& $PY -u _analysis/m41_armv7_perms.py        # A 合成矩阵 + B 真固件第二核（约 21 s）
& $PY -u _analysis/m31e_uc_mmu_probe.py     # 旧探针：可见全 manager 下全部放行（反证其无效）
```

本次实测输出（2026-12-15 02:33–02:35，本机时钟）：A 部分 2×2×3×2×2 = 48 格；B 部分 5 个变体；
B 的 0x502/0x912/0xD12 都在 ins=418,334 触发 `pabt @0x3C`（mode 0x10 User），0x902/0x012 都跑满 470,000 条。

---

## 8. 时间线与文件

| 时刻（本机） | 事项 |
|---|---|
| 02:08 | 收到「分析进度/方向、设计长程计划」；读 v16 收口 / 本轮计划 / 缺口表 / 冲突报告 |
| 02:2x | 核对 E53 的 AP/XN 结论；用 Linux hwdef + QEMU `get_phys_addr_v6` 对照位定义；发现 AP=2 是 URO_SRW |
| 02:3x | 合成矩阵（48 格）与真核变体确认；发现 DACR 实际 0x5555FFFF（dom0–7 manager）；m31e 全 manager 失效 |
| 02:36 | 归并为 `_analysis/m41_armv7_perms.py`；清理探索脚本（m40_* 草稿已删） |
| 02:3x | 写本报告；状态复核（check_all 31.8 s 四绿；verify_evening 8 段 14 项全 OK） |

文件：`_analysis/m41_armv7_perms.py`（探针）、`_analysis/m41_report.md`（本报告）；计划见 `docs/PENTAX-K3II-自主长程计划-v17.0-2026-12-15.md`。
