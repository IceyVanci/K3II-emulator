# E48：把 prefetch abort 真的投递给第二核 —— 固件致命处理器的执行证据（2026-12-14 凌晨，本机时钟）

> 结论一句话：第二核的 pabt 处理器**在模拟器里本来也跑不起来**，卡点不是 AP、不是 domain，
> 而是固件自己把 `0x0`–`0xFFFFF` 这一段的页表项写成了 **XN=1（execute-never）**；
> 只在运行期把这一位清掉，固件的致命处理器就真的执行并打印它自己的原文，然后停在 `b .`。
>
> **【E54 更正 · 2026-12-15】** 本报告的执行证据与「XN=1 是唯一阻塞」仍成立；需更正三处读法：
> ① 第 10 行「当时认为 Unicorn 无法执行 AP=2 页」是历史误读——真因是未清 XN，Unicorn **同时判 AP/XN/domain**（AP=1+XN=0 在 User 下被拒）；
> ② 下表 `0x712`/`0x702` 原标「AP=2 dom0」是**标错**（实为 AP=1 dom8，见下）；③ 低 1MB 是 **dom8(client)**，AP=2 是「用户只读/特权读写」不是「仅特权」；
> 固件 DACR=0x5555FFFF（dom0–7 manager / dom8–15 client）；高段 dom0 manager ⇒ XN/AP 被跳过。证据 `_analysis/m41_report.md`。
>
> **【E56 更正 · 2026-12-16 02:xx】** 本报告 §3 表「CPSR→0x200000D7（abort 模式）」是旧掩码（`|0xC0` = I+F）的实测值。E55-5 已改为 `(cpsr & ~0x1F) | 0x17 | 0x180`（A=1、I=1、F 保留；QEMU v8.2.0 helper.c:10850–10858 对照）→ 同一旧 CPSR 0x20000010 下现在是 **0x20000197**；SPSR=0x20000010、LR=0x40、PC=0x0C 不变。见 `_analysis/m42_semantics_audit.md` §2 E55-5 / §6 补记。

## 1. 为什么要做（E47 的遗留）

- E47 的 `run_demo --core2` 只在第一次 prefetch abort 处停下，**如实报告**固件会打印什么；
  它并没有执行那个处理器（当时认为 Unicorn 无法执行 AP=2 页）。
- 本轮把「异常投递」补齐：按 ARM 语义进入 abort 模式、写 SPSR/LR、跳到固件自己的向量。

## 2. 方法（四步，都有脚本）

| 脚本 | 做什么 | 关键结果 |
|---|---|---|
| `_analysis/m31b_exc_deliver.py` | 用 `svc_entry="exc"` 投递到 0x3764 | 投递后**还是** prefetch abort（40 次投递-再 fault、0 条执行） |
| `_analysis/m31c_xn_test.py` | 跑到首次 pabt，dump L1 表 + 试清 XN 位 | L1[0]=0x912（AP=2、XN=1、dom=8）；只清 XN 仍失败（当时只改了 XN，未改对） |
| `_analysis/m31d_pagetable_matrix.py` | **页表补丁矩阵**（6 个变体，各跑一遍） | 只有 XN 位是开关：AP/domain 怎么改都没用 |
| `_analysis/m31g_fatal_exec.py` / `m31i_fatal_print.py` | 清 XN + 从真实向量 0x0C 投递 + 抓 UART | 处理器执行 2,227 条，打印 42 字符，停在 0x376C |

矩阵（每行都是「投递后 0x3764 是否被执行」）：

| L1[0] | AP | XN | domain | 处理器执行 |
|---|---|---|---|---|
| 0x912（原样） | 2 | **1** | 8 | ✗（21 次 pabt，PC 被推到 0x37B4） |
| 0x902 | 2 | **0** | 8 | ✓ |
| 0xD12 | 3 | **1** | 8 | ✗ |
| 0xD02 | 3 | **0** | 8 | ✓ |
| 0x712 | **1** | **1** | 8 | ✗ |
| 0x702 | **1** | **0** | 8 | ✓ |

⇒ **XN 位是唯一阻塞点**；abort 模式下 AP=2 允许特权取指，domain 8 也不是 no-access。

> **【E54 更正 · 2026-12-15】** 末两行原标「AP=2 XN=1/0 dom0」是标错：`0x712`/`0x702` 实为 **AP=1 XN=1/0、dom8**（m31d 未测 domain 对照）。
> 结论「XN 是唯一开关」在 client dom8 下仍成立；真正 domain 对照（dom0 manager 时 AP=0/XN=1 也放行）见 `_analysis/m41_report.md`。

## 3. 执行证据（m31i 实测）

| 项 | 值 |
|---|---|
| 故障点 | `prefetch abort @ 0x3C`（来自 `0x0100F3A8`，CPSR=0x20000010 = User） |
| 投递 | CPSR→**0x20000197**（abort 模式；**E56 更正**：旧掩码 I+F 的 0x200000D7 → 现 A+I、F 保留）、SPSR=0x20000010、LR=0x40、PC=**0x0C**（真实向量入口） |
| 路径 | `0x0C → 0x3764 → 0x3768 → 0x0100F7F8 → 0x020B5278 → 0x020B527C → 0x020B5280 → 0x02027610 → …` |
| 打印实现 | `0x020B5278` 取格式串 `0x020B5320`，调 `0x02027610`（格式化）→ `0x020275C8/0x020275A0`（逐字符写 USIO） |
| UART | 42 次半字写，地址 `0x30080054`；状态位读 `0x3008005D` bit2（TX ready） |
| **固件实际输出** | **`C Core Prefech Abort before PC-00000040!\r\n`** |
| 之后 | 回到 `0x376C` 的 `b .`，**永久停住**（投递后共执行 2,227 条） |
| 全程条数 | 420,561 = 418,334（到故障）+ 2,227 |

两处宿主辅助（都只改**运行期内存**，镜像零改动）：
1. `L1[0]` 的 XN 位：`0x00000912 → 0x00000902`；
2. `USIO 0x3008005D <- 0x04`（TX-ready；这颗芯片没有建模，不补会卡在 0x020275B4 的轮询）。

## 4. 必须更正 E46/E47 的三处说法

| 旧说法（E46/E47） | 实测（E48） |
|---|---|
| 格式串是 `...Fatal Error... before PC-%08X!\n` | **全镜像搜 `Fatal` 命中 0 次**；真实三条串在 `0x020B52xx`：`C Core Undefined Instruction` / `C Core Prefech Abort` / `C Core Data Abort before PC-%08X!\n`（`Prefech` 是固件自己的拼写） |
| 三条文案与向量**错位一格** | **没有错位**：undef→`0x3758`→Undefined Instruction；pabt→`0x3764`→Prefech Abort；dabt→`0x3770`→Data Abort。旧结论来自把三条串按 `0x020B52F4/0x020B5324/0x020B534C` 错配到处理器上 |
| 打印的是故障地址（`PC-0000003C`） | 打印的是 **LR = 故障地址 + 4 = `00000040`**（处理器入口第一条就是 `mov r0,lr`） |

→ `k3ii/host/core2boot.py` 的 `firmware_says`、`run_demo.py` 的说明、`verify_evening.py` 的断言都已按实测改掉；
`Fatal Error: Data Abort ...` 那句是**编造文本**，本轮删除。

## 5. 真机语义判定（比 E47 更准的一句）

- ARMv7 规定段描述符 XN=1 ⇒ **任何模式**都不许取指。所以真机上第二核一旦打开 MMU，
  它放在 `0x0` 的向量表就**整体不可取指**：任何异常（undef/svc/pabt/dabt/irq）都会变成
  「取指失败 → 再异常 → 再失败」的**双重故障/锁死**，不会走到打印。
- 打印 + `b .` 那条路只在「该区可执行（MMU 关）」时成立 —— 早启动阶段的异常才会这样报。
- **模拟器偏离（必须写进诚实边界）**：本模拟器的 SVC 是**直投分派器**（`svc_entry="lr_pc"`），
  真机上这些 SVC（MMU 开之后共 803 次）会因向量区 XN 而锁死。这是保真度缺口，不是固件行为。

## 6. 复现

```powershell
$PY = 'C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe'
& $PY _analysis/m31d_pagetable_matrix.py    # 6 变体矩阵（约 20 s + 主机启动）
& $PY _analysis/m31i_fatal_print.py         # 抓固件真实输出（约 15 s + 主机启动）
& $PY run_demo.py --core2-fatal             # 一条命令看结果（E48 块）
& $PY _analysis/verify_evening.py           # 一条命令复核（含 E48）
```

## 7. 诚实边界

1. 执行固件处理器需要**两次宿主辅助**（清 XN、补 UART ready）；默认 `--core2` 不执行，只如实报告；
2. UART 输出是**捕获到的写序列**，不是真机串口波形；字符按半字低字节还原；
3. `m31e*` 的合成 Unicorn 探针（在最小环境里试 MMU）**结果不可用**：它测出 MCR 写 SCTLR 不生效，
   与真实第二核（改页表位会改变行为）矛盾，说明该合成环境的 page-table 启用路径不成立；本报告不采用其结论；
4. 2,227 条里包含打印函数的完整路径；具体函数名未逐个定名（只有地址）。
