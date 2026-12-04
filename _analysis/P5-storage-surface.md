# P5 — 存储通路（eMMC / NAND / flash / SD）摸底

对象：`_analysis/p0_image.bin`（16,838,656 B = 0x100F000，装载基址 **0x02000000**，ARMv7-A / ARM 态）。
**本文所有 VA − 0x02000000 = 文件偏移**，可直接按偏移复核。

证据口径（全文统一）：

| 标记 | 含义 |
|---|---|
| **[实测]** | 我本轮脚本的输出，脚本与产物见 §8 |
| **[推断]** | 由实测数据推出，理由写在同句 |
| **【未知】** | 没测到 / 测了但分不清，附查法 |

---

## 0. 结论速览

1. **镜像里没有 eMMC 语义**：`emmc` 全镜像 **0** 次命中，`nand` **0** 次，`sdhc` **0** 次，`sdcard` **0** 次，`scsi` **0** 次。[实测]
   有的是：**SD/SDIO/iSDIO 卡驱动 + FAT12/16/32/exFAT 文件系统 + 一组 CFlash\* 类**（15 个类名，见 §2.3）。
2. **0x30000000..0x3FFFFFFF / 0xD0000000 段共有 495 个不同字面量、1,401 个 `ldr` 物化点**；按"基址 + 立即数"归并后得到 **213 个被访问的基址、753 个不同访问点**。[实测]
   高频第一名 **0xD0014000（92 个访问点 / 46 个偏移）**，第二名 **0xD0001000（58 点）**，第三名 **0x30018000（55 点，字节宽访问）**。
   其中 **0xD0014000 与 0x30018000 在启动路径上一次都没被访问过**；0xD0001000 被读过，但它是 pinmux（`k3ii/board/k3ii.json` 的 `pinmux` 项，实测 0xD0001020 读 7 次、0xD000103C 读 15 次）。完整 MMIO 读普查见 §6.4。
3. **有明显的"命令-响应"结构，但不在原始寄存器层，而在 iSDIO 消息层**：
   格式串 `host : cmd %04x seq %08x | card : cmd %04x seq %08x` @0x0272F210、`cmd13 failed! in isdio cmd %04x` @0x0272F248，
   使用者 0x0272F144 / 0x0272F178，比较的是 host 与 card 两侧的 (cmd16, seq32) 字段。[实测]
   寄存器级 `CMD/ARG/RESP` 三元组**没能确证**，标【未知】（§4.5 给查法）。
4. **文件系统是真的**：MBR/BPB/exFAT 引导扇区字段转储函数在 **0x0271F1AC–0x0271F27C**，14 个字段标签在 0x0271F29C–0x0271F408（`PartitionOffsetHi/Lo`、`FATOffset`、`FATLength`、`ClusterHeapOffset`、`FatCount`…）；
   **引导扇区尾签名 0xAA55 在 7 处被比较**：0x02E85CAC / 0x02E89168 / 0x02EBC40C / 0x02EBC5BC / 0x02EBC610 / 0x02EBC6F8 / 0x02EBD4B8，全部落在 0x02E80000–0x02EC0000 的 FAT 模块内。[实测]
   注意：`BLOCK.REG` 这个字面串在镜像里 **不存在（0 次）**，真正的转储名格式是 `IO_<块>.<寄存器>.bit.<字段>`（`IO_PRO` 100 条，首条 0x024C8984）。[实测]
5. **最重要：存储初始化不在"复位 → WFI 空闲"这条已执行路径上。**
   3,539,094 条指令、82,207 个不同指令字（≈321 KiB，占 16 MiB 的 1.96%）、520 个 4 KiB 页；
   **20 个存储相关格式串的引用点，0 个被执行**（逐条列表见 §6.3）；
   整个 0x30020000 / 0x30030000 / 0x30018000 窗口 **一次都没被读写**。[实测]
6. 它卡在 **T-Kernel 调度器空闲**：`0x02151A20 ldr ip,[fp]; cmp ip,#0; 0x02151A28 bleq 0x022EC460`，
   而 0x022EC460 就是一个两指令叶子函数 `wfi; bx lr`。停下瞬间 `fp=0x4030811C`、`[fp]=0x00000000`、`LR=0x02151A2C`、`CPSR=0x60000193`（SVC 模式、I=1）。[实测]
   本轮的模拟器**没有配置任何中断源**（`irq.period=0, raised=0, taken=0`），所以 WFI 在模型里是终点。

---

## 1. 方法与可复现命令

```powershell
cd F:\gfx100s-emulator\pentax
py -3 _analysis/p5_str.py        # 关键词字节级计数
py -3 _analysis/p5_str2.py       # 字符串游程 + 地址
py -3 _analysis/p5_index.py      # 全镜像引用索引（60,294 条 ldr-literal / 5,960 条 ADR / movw-movt）
py -3 _analysis/p5_acc.py        # 字面量 → 基址 → [Rn,#imm] 单块常量传播，产出 p5_acc.json
py -3 _analysis/p5_run2.py       # 跑到 WFI：PC 位图 + 设备写日志 + journal
py -3 _analysis/p5_final.py      # 完整 MMIO 读写普查
py -3 _analysis/p5_final2.py     # 每个存储串的引用点是否被执行
```

### 1.1 三个必须先讲清楚的方法学坑（本轮实测踩到并已修正）

**(a) capstone 的 `disasm()` 遇到无法解码的字就停止整段，不会跳过。**
第一版我用 `md.disasm(img, addr)` 逐 64 KiB 线性扫描，结果整张镜像只解出 **382 个** `ldr` 字面量站点；
打开 `md.skipdata=True` 并对 `i.id==0` 的伪指令跳过之后，同一统计变成 **60,294 个**。差 158 倍。
本报告 §3 的所有数字都来自修正后的版本。

**(b) PC 相对 `ldr` 会被 capstone 记为"写 PC"。**
我一开始用 `if PC in regs_write: break` 判断基本块结束，结果每条 `ldr rX,[pc,#imm]` 都被当成块尾，
传播永远只走 1 条指令，得到 "1 个基址、2 次访问" 的荒谬结果。正确判据是：分支助记符（b/bl/blx/bx）、pop、或 `ops[0].reg==PC`。

**(c) 本镜像的字符串引用几乎全部是 `add rX, pc, #imm`（ADR），不是字面量池。**
例如 `SendExtCSD_MMC Error!` @0x0275AC64 的字面量池站点数 = **0**，ADR 站点 = **1**（0x0275AADC）。
所以只做"字面量池 xref"会漏掉全部日志/转储串。本报告用 `p5_index.py` 同时建了 ADR 索引。

---

## 2. Q1：存储相关的类名 / 字符串

### 2.1 关键词字节级计数（大小写不敏感，整镜像 16,843,008 字节）

| 关键词 | 字节命中 | 含该词的字符串游程数 | 说明 |
|---|---|---|---|
| `emmc` | **0** | 0 | 镜像里没有这个词 |
| `mmc` | 32 | 31 | 只有 1 条真正有意义的（`SendExtCSD_MMC`），其余 30 条是数据区噪声（如 `MbRGTP[`、`UmMCTGP`） |
| `sdio` | 33 | 33 | 全部有意义（iSDIO 调试表 + CCCR 转储） |
| `nand` | **0** | 0 | 无 |
| `flash` | 27 | 26 | 15 条 CFlash\* 类名 + 1 条超时串；其余是"闪光灯曝光"（`CAeFlashExposure`、`PreFlash`），**与存储无关** |
| `extcsd` | 1 | 1 | 0x0275AC64 `SendExtCSD_MMC Error!` |
| `mbr` | 132 | 84 | **全部是噪声**：出现在 0x02E29xxx–0x02E2Dxxx 的乱码游程里（`MbRGV`、`MbRGTP[`…），无一条是 MBR 语义 |
| `fat` | 13 | 13 | 见 §2.2 |
| `partition` | 2 | 2 | 0x0271F328 `PartitionOffsetHi %d`、0x0271F344 `PartitionOffsetLo %d` |
| `sdhc` / `sdcard` / `scsi` / `storage` | 0 | 0 | 无 |

【实测】`p5_str.py`。

### 2.2 真正有意义的字符串（地址 = VA）

**flash / 块设备驱动类名**（RTTI 名表，位于 0x020D13xx–0x020D22xx 与 0x020D97xx）：

| 串 | 地址 |
|---|---|
| `13CFlashTrigger` | 0x020D1319 |
| `14CFlashInternal` | 0x020D13DD |
| `14CTestFlashInfo` | 0x020D1498 |
| `16CTestAfFlashInfo` | 0x020D16AC |
| `18CFlashDataManager2` | 0x020D1916 |
| `18CFlashMemoryDriver` | 0x020D192B |
| `19CFlashCommunication` | 0x020D1A02 |
| `21CFlashInternalFactory` | 0x020D1C68 |
| `22CExtFlashDriverFactory` | 0x020D1DF0 |
| `25CFlashMemoryDriverFactory` | 0x020D2143 |
| `26CFlashCommunicationDriver2` | 0x020D227B |
| `26CFlashCommunicationFactory` | 0x020D2298 |
| `17CFlashDataManager` | 0x020D9768 |
| `22CFlashCommunicationInt` | 0x020D97A8 |
| `25CFlashCommunicationDriver` | 0x020D97C1 |

**这 15 个名字全部只有 1 个引用点**（不是代码引用，而是名字表里的名字指针）：
0x020D192B ← 字 0x020D0944；0x020D1C68 ← 0x020D0B10；0x020D2143 ← 0x020D0D80；0x020D2298 ← 0x020D0E0C；
0x020D1319 ← 0x020D050C；0x020D13DD ← 0x020D058C。表项形如 `[名字指针][?][0x020D5124][下一项]`，
0x020D5124 在整表里反复出现，[推断] 是一个共享的 type_info/描述符占位。[实测 `p5_rtti.py`]

**SD / SDIO / 卡信息转储串**（这是本镜像最集中的一块"存储语义"）：

| 串 | 地址 |
|---|---|
| `iSDIO_SendCommand Error` | 0x027597A2 |
| `SCR Register` 表头 + `SCR_STRUCTURE/SD_SPEC/SD_SPEC3/SD_SPEC4` … | 0x027597F4 / 0x0275982C–0x02759934 |
| `1bit bus width %02x` / `4bit bus width %02x` | 0x02759960 / 0x0275998C |
| `ExtRegMultiBlock (CMD58/CMD59)` / `ExtRegSingleBlock (CMD48/CMD49)` / `SetBlockCount (CMD23)` / `SppedClassControl (CMD20)` | 0x027599B8 / 0x027599E4 / 0x02759A10 / 0x02759A3C |
| `CID Register` 表头 + 厂家/产品名/序列号 | 0x02759B7C / 0x02759BB4–0x02759C6C |
| `CSD Register` 表头 + 22 个字段（`C_SIZE`、`TRAN_SPEED`、`CCC`、`READ_BL_LEN`…） | 0x02759EDC / 0x02759F14–0x0275A528 |
| `SendExtCSD_MMC Error!` | 0x0275AC64 |
| `cmd13 failed! in isdio cmd %04x` | 0x0272F248 |
| `host : cmd %04x seq %08x | card : cmd %04x seq %08x` | 0x0272F210 |
| `SDIO Revision %02x` / `CCCR` 表头 / `I/O Enable`… | 0x027314CC / 0x02731480 / 0x0273150C–0x027325E8 |
| `check isdio regs :` / `set isdio command timeout : %dms` | 0x027825FC / 0x027AA3DC |
| `isdio_dbg_cmd48` / `cmd49` / `isdio_fcap` / `isdio_cccr` …（13 个调试命令名） | 0x02A79A90–0x02A79CF7 |

**文件系统串**：

| 串 | 地址 |
|---|---|
| `TotalSectorCount/SystemID/SectorsPerTrack/TotalHeads/SectorsPerCluster` | 0x0271F29C / 0x0271F2B8 / 0x0271F2D4 / 0x0271F2F0 / 0x0271F30C |
| `PartitionOffsetHi/Lo` `VolumeLengthHi/Lo` | 0x0271F328 / 0x0271F344 / 0x0271F360 / 0x0271F37C |
| `FATOffset` `FATLength` `ClusterHeapOffset` `ClusterCount` `FatCount` | 0x0271F398 / 0x0271F3B4 / 0x0271F3D0 / 0x0271F3EC / 0x0271F408 |
| `Memory Status - FAT System %02x` | 0x027327C8 |
| `FAT12` / `FAT16` / `FAT32`（第一组） | 0x02A79996 / 0x02A799A8 / 0x02A7999F |
| `FAT12` / `FAT16` / `FAT32`（第二组，FAT 模块内） | 0x02EBC506 / 0x02EBC510 / 0x02EBC518 |
| `exFat Format Parameters` / `EXFAT` | 0x029E3E10 / 0x029E5537 与 0x02EBD6C1 |

**卡槽 / 卡协议（非块设备，但同一条卡通路）**：

| 串 | 地址 |
|---|---|
| `FLUCARD_for_PENTAX` | 0x02009088、0x021A0118、0x022C0118（三份拷贝） |
| `flucard initializing...` / `flucard is ready` / `flucard is not ready` | 0x027816CC / 0x027AB3D0 / 0x027AB3E4 |
| `EyeFiCard_RecvResponse timed out...` / `Failed to create "EYEFI" directory in the card` | 0x02E8CE3C / 0x02E8D678 |
| `No Card` / `CARD ERROR` / `>>>  EJECT CARD  <<<` / `CARDDOOR OPEN` | 0x0285C018 / 0x0284756C / 0x02847238 / 0x028379D4 |
| `DSP ADJ DAT CAMERA=>SD` / `DSP ADJ DAT SD=>CAMERA` / `DSP_ROM_STORE` / `C:\KB%03ldDSP.BIN` | 0x02838894 / 0x028388AC / 0x02835B88 / 0x02836AE0 |
| `UPDATING DSP FIRMWARE` / `SECTOR` / `ERASE` / `PROGRAM` / `VERIFY` | 0x0200F17E / 0x0200F15E / 0x0200F166 / 0x0200F16E / 0x0200F176 |

> 最后一行【推断】是"把 DSP 固件写进 flash"的 UI 流程：SECTOR/ERASE/PROGRAM/VERIFY 是典型的 NOR/NAND 编程步骤措辞，
> 且同一块里紧跟着 `UPDATING DSP FIRMWARE`、`NEVER POWER OFF`。**没有**任何代码地址证据表明它写的是哪颗器件。

### 2.3 数量结论

- 有语义的存储相关字符串游程：**约 120 条**（flash 类名 15 + SD/SDIO 约 60 + FS 约 20 + 卡槽/EyeFi 约 25）。
- `emmc`/`nand`/`sdhc`/`scsi`/`storage`：**0 条**。
- 【推断】这就是一台 SD 卡槽机器（SD 4-bit 上限：有 `1bit/4bit bus width`，**没有** `8bit`、`HS200`、`HS400`、`RPMB`、`boot area`），
  内部程序存储器走的是 `CFlash*` 那一套（名字叫 flash，不叫 eMMC/NAND）。

---

## 3. Q2：0x30000000..0x3FFFFFFF 与 0xD0000000 段的字面量基址

### 3.1 统计口径

- 全镜像 PC 相对 `ldr` 站点 **60,294**，其中目标字落在 0x3xxxxxxx / 0xDxxxxxxx 的 **1,401** 个站点，对应 **495 个不同字面量**。[实测 `p5_index.py`]
- `movw/movt` 对这一区间**零贡献**：全镜像只配出 **18** 对 movw/movt，没有一对落在 0x3/0xD 区间。[实测]
- 以每个 `ldr` 站点为起点做单基本块常量传播（跟踪 `mov rX,rY`、`add/sub rX,rX,#imm`、链式 `ldr pc`），
  记录 `[Rn,#imm]` 的读/写，得到 **213 个被访问基址、753 个不同访问点**。[实测 `p5_acc.py`]

### 3.2 Top 20（按"不同访问点"排序）

| # | 基址 | 访问点数 | 读/写 | 偏移数 | 偏移（hex） | 代表访问点（PC） |
|---|---|---|---|---|---|---|
| 1 | 0xD0014000 | 92 | 54/38 | 46 | 0 100 104 108 10C 110 114 118 11C 120 … | 024FC750 024FC764 025C0540 025C054C |
| 2 | 0xD0001000 | 58 | 58/0 | 9 | 0 4 C 10 2C 30 34 38 3C | 020AAC2C 02306524 024B1B7C 024B6ED0 |
| 3 | 0x30018000 | 55 | 18/37 | 47 | 0 2 4 5 8 9 D 33 48 49 4A 75 … | 02545E80 02545E94 02545EA8 02545EB4 |
| 4 | 0xD0002000 | 38 | 36/2 | 13 | 0 8 C 10 1C 20 24 2C 44 54 100 11C 378 | 0200BF5C 0200BFB4 0200C2F4 02020748 |
| 5 | 0xD0010000 | 31 | 23/8 | 14 | 0 4 8 C 34 38 44 48 50 54 100 120 130 134 | 024FC560 024FC574 024FC584 024FC598 |
| 6 | 0x30070000 | 24 | 24/0 | 14 | 0 10 108 10C 114 118 120 124 13C 308 30C 314 318 33C | 028209FC 02820A18 02820AB8 02820AD0 |
| 7 | 0xD0001020 | 12 | 12/0 | 1 | 0 | 020201A8 020201BC 020201D0 020201E4 |
| 8 | 0xD0020000 | 10 | 9/1 | 2 | 0 10 | 024FC4B4 024FC4C8 024FC4D8 024FC4EC |
| 9 | 0x30080000 | 7 | 4/3 | 3 | 51 54 5D | 02027504 020275A4 020D9BBC 020D9BCC |
| 10 | 0xD0000000 | 6 | 6/0 | 3 | 4 10 20 | 0203760C 0205C288 0251F960 0254CF04 |
| 11 | 0xD0001004 | 4 | 0/4 | 1 | 0 | 02020170 020202EC 022E68A0 022E70B8 |
| 12 | 0xD0001008 | 4 | 0/4 | 1 | 0 | 0202017C 020202F8 022E68AC 022E70C4 |
| 13 | 0xD000100C | 4 | 0/4 | 1 | 0 | 02020188 02020304 022E68B8 022E70D0 |
| 14 | 0xD0001010 | 4 | 0/4 | 1 | 0 | 02020194 02020310 022E68C4 022E70DC |
| 15 | 0xD0001014 | 4 | 0/4 | 1 | 0 | 020201A0 0202031C 022E68D0 022E70E8 |
| 16 | 0xD000102C | 4 | 0/4 | 1 | 0 | 02020134 02020328 022E6864 022E70F4 |
| 17 | 0xD0001030 | 4 | 0/4 | 1 | 0 | 02020140 02020334 022E6870 022E7100 |
| 18 | 0xD0001034 | 4 | 0/4 | 1 | 0 | 0202014C 02020340 022E687C 022E710C |
| 19 | 0xD0001038 | 4 | 0/4 | 1 | 0 | 02020158 0202034C 022E6888 022E7118 |
| 20 | 0xD000103C | 4 | 0/4 | 1 | 0 | 02020164 02020358 022E6894 022E7124 |

（0xD 段 204 个基址、0x3 段 9 个基址。完整表在 `_analysis/p5_acc.json`。）

### 3.3 0x3xxxxxxx 段全部 9 个基址（这一段才是"可能是存储"的地方）

| 基址 | 访问点 | 读/写 | 偏移 |
|---|---|---|---|
| 0x30018000 | 55 | 18/37 | 0 2 4 5 8 9 D 33 48 49 4A 75 76 77 78 79 82 EC ED EE …（共 47 个，多为字节宽） |
| 0x30070000 | 24 | 24/0 | 0 10 108 10C 114 118 120 124 13C 308 30C 314 318 33C |
| 0x30080000 | 7 | 4/3 | 51 54 5D |
| 0x30011000 | 1 | 1/0 | 64 |
| 0x30012000 | 1 | 1/0 | 1C |
| 0x30012820 | 1 | 1/0 | 0 |
| 0x3001282C | 1 | 1/0 | 0 |
| 0x30020000 | 1 | 1/0 | 0 |
| 0x30030000 | 1 | 1/0 | 0 |

**这 9 个的归属（有证据的）：**

- **0x30018000 = HDMI 相关，不是存储。** [实测] 使用者代码在 0x02544xxx–0x02546xxx，同页字符串：
  `trace IO_HDMI` @0x0254649D、`*=========== +0 +1 +2 … +F |` @0x025464AC、`*30018%03x` @0x025464EC、
  `%02x ` @0x025464FC。即一段按字节打印 `0x30018xxx` 寄存器内容的 trace（55 个访问点里 37 个是字节宽写）。
- **0x30070000 = CPU/DSP 侧握手块，不是存储。** [实测] 使用者 0x028209F4 一带，同页字符串
  `[Scheduler] SRIC Handshake NG!!` @0x028248F8。寄存器访问全部是读（24/0），偏移到 0x33C。
- **0x30080000 = USIO（串口）**，与 `k3ii/board/k3ii.json` 的 `usio` 项一致；实际访问偏移 0x51/0x54/0x5D（3 个），
  与板级注释里 "TX 例程 0x02707380" 对得上。[实测 + 交叉]
- **0x30012000 = DSP 异常处理路径，不是存储。** [实测] 0x0273D024 `ldr r0,[pc,#0xf4]` → 池 0x0273D120 = **0x30012000**；
  随后对 +0x1C/+0x2C/+0x3C/+0x4C 做 `bfc r1,#15,#17`（清 bit15..17）再 `orr #0x200`（置 bit9）回写。
  同一函数的池里紧跟着 0x0273D128 = `"DSP "` 与 `"DSP Undefined Instruction before PC-%08X LR-%08X!"` @0x0273D128、
  `DSP Prefech Abort…` @0x0273D15C、`DSP Data Abort…` @0x0273D188。
  **结论：0x30012000 是 DSP 侧的异常/状态块，之前的记录把它当"通道寄存器"是对的，但它不承载块设备。**

> 就 §3.3 这 9 个基址逐条看过的访问形态：**没有任何一个具备 `CMD/ARG/RESP` 三元组 + 数据端口的特征**
> （0x3002/0x3003 只有 +0x00/+0x10/+0x20…+0x70 的 0x10 步进、各 1 个访问点；0x30018000 是 HDMI 的字节流窗口；
> 0x30070000/0x30080000/0x30012000 已分别定性为 SRIC 握手 / USIO / DSP 状态）。
> 0x3001xxxx 里还有 0x30010000、0x30013000、0x30014000… 这些**没有出现在字面量扫描里**的块（只能通过运行时基址访问），本轮没查。
> 因此"存储控制器基址"**没有被证实**，标【未知】。

### 3.4 一个必须说清的否定结论：0xC6000000 / 0xC7000000 不是存储

这两个块在启动路径上**被读过**（§6.4），所以必须解释清楚它们是什么。

[实测] 它们在镜像里各只有 **1 个 4 字节对齐**出现：

```
0x029DCFD4: C6000000 00000103 00000060 0000007E 000000C5 00000001
0x029DCFEC: C7000000 00000104 00000063 0000007E 000000C5 00000001
```

而紧邻其前的字符串（0x029DCF90 起）是
`"### CMultiImageProcessUnitInformationTableDriver::Dump() ###"`。
即这两项属于 **CMultiImageProcessUnitInformationTable**（多级图像处理单元信息表 =
S2 报告里那 12 个 `CMultipleImageProcess*` 子块的那条流水线）。**不是存储。**

（其余 198 / 214 次"命中"都是非对齐字节巧合，例如 0x020BC8xx 那张 `00..CA` 的字节置换表里
`C6 00 00 00` 恰好是"表项 0xC6 + 三个 0"。这一点我最初误判成"0xC?000000 基址表"，已纠正。）

---

## 4. Q3：块设备读写函数在哪？有没有"命令-响应"结构？

### 4.1 存储软件栈的分层（按地址给证据）

| 层 | 地址区间 | 证据 |
|---|---|---|
| 传输包装层 | **0x0256D0E4–0x0256D1BC** | 0x0256D104：`push {r4,r5,r6,lr}` → `bl 0x025D276C` 建消息 → `ldr r0,[r6]; ldr r1,[r0]; ldr r5,[r1,#0x30]; blx r5` 虚调用 → `bl 0x025D28B0` 判错 → `eor r4,r0,#1` 取反返回 |
| 无超时轮询 | **0x0256D9C0** | `ldr r0,[r4]`（r4 = obj+0x418）→ `bl 0x0256FB7C` 置位 → `bl 0x0256FBD4` 取 bit1 → `beq` 回跳。**没有计数器、没有超时** |
| 寄存器访问器库 | **0x0256F744–0x0256FBE4** | 一族 12 字节的取值器：`ldr r0,[r0]`（解引用对象拿到 MMIO 基址）→ `ldr r0,[r0,#0x24]` → `ubfx r0,r0,#18,#1` / `#17` / `#16` / `#11` / `#10` / `#9`（0x0256F758 / 0x0256F768 / 0x0256F778 / 0x0256F788 / 0x0256F798 / 0x0256F7A8），以及 +0x2C 上的 `#1,#1` / `#2,#1` / `#6,#2` / `#8,#8` 与 `bfi r2,r1,#0x10,#4`。基址字段是 **+0x24 与 +0x2C** |
| iSDIO 命令/应答层 | **0x0272EE00–0x0272F18C** | 格式串 `host : cmd %04x seq %08x \| card : cmd %04x seq %08x` @0x0272F210（ADR 站点 0x0272F144）；`cmd13 failed! in isdio cmd %04x` @0x0272F248（ADR 0x0272F178）；宿主/卡两侧字段由 0x025D3ACC/AD4/ADC、0x025D3670/678 取出后逐项比较 |
| SD 卡寄存器解码 | **0x02759684–0x0275A5xx** | SCR(0x027597F4)、CID(0x02759B7C)、CSD(0x02759EDC) 三张表共 60+ 个字段标签，每个标签由 `add r0,pc,#imm` 取址后送 `bl 0x027073EC`（打印） |
| ExtCSD 发送 | **…–0x0275AAE8**（函数尾 `pop {r4,r5,r6,pc}`） | 0x0275AADC `add r0,pc,#0x180` → 0x0275AC64 `SendExtCSD_MMC Error!`；0x0275AAB4 `movw r1,#0xfff; cmp r0,r1` 校验长度；0x0275AAB0 调 0x0259A240；0x0275AAC4 调 0x0259A414。下一个函数从 0x0275AAEC `push {r4,r5,r6,lr}` 开始 |
| 卡信息对象清零 | **0x02754144** | `mov r1,#0; mov r2,#0x100`，然后 `strb/strh/str` 逐字段清 0x100 字节：+0x00、+0x02、+0x04、+0x06、+0x08、+0x0A、+0x0B、+0x0C、+0x0E(=0x100)、+0x10、+0x14…+0x28 |
| FAT/exFAT 文件系统 | **0x02E80000–0x02EC0000** | §5 |

### 4.2 对象内的字段（从使用者反推，[实测]）

SD 类方法里 `r4 = this`，用到的字段：

- `[this+0x24]`：一个设备句柄（`ldr r0,[r4,#0x24]; bl 0x0256D104`）
- `[this+0x2C]`（字节）：状态/错误标志（`strb r5,[r4,#0x2c]`）
- `[this+0x31] [this+0x37] [this+0x38]`（字节）：模式/标志位；0x0275AAA0 处 `ldrb r0,[r4,#0x37]; cmp r0,#2` 是"模式==2 才继续"
- `this+0x108 / this+0x118`：两块内嵌缓冲区（`add r0,r4,#0x108; bl 0x0259A240`）

### 4.3 "命令-响应"结构：**有，但在消息层**

[实测] 0x0272F124–0x0272F14C 的指令序列：

```
0272F124  ldr  r0,[sp,#0x1c]        ; 消息对象
0272F128  bl   0x025D3678           ; 取字段 A
0272F12C  mov  r8,r0
0272F130  ldr  r0,[sp,#0x1c]
0272F134  bl   0x025D3670           ; 取字段 B（cmd）
0272F138  ldr  r3,[sp,#0x10]
0272F13C  mov  r1,r0
0272F140  mov  r2,r8
0272F144  add  r0,pc,#0xc4          ; -> 0x0272F210  "host : cmd %04x seq %08x | card : cmd %04x seq %08x"
0272F148  str  sb,[sp]
0272F14C  bl   0x027073EC           ; 打印
```

即：**struct { cmd:u16, seq:u32, ... }**，host 侧与 card 侧各一份，逐字段比对；不一致就走 0x0272F178 的
`cmd13 failed! in isdio cmd %04x`。
0x0272F164–0x0272F16C 还提供了一条 `mov r5,#1; strb r5,[r4,#0x2c]`（置错误态）的分支。

### 4.4 块读写函数本体

【未知】没有找到"读一个块"的函数边界。
可以确定的是：**扫描结果是 0 个 `ReadBlock`/`WriteBlock`/`LBA`/`sector read` 形态的字符串**（`readblock` 0 次、`writeblock` 0 次、`lba` 0 次），
[推断] 所以块读写不是靠日志串能定位的，只能靠对象/虚表跟踪。

### 4.5 【未知】项与查法

| 未知 | 查法 |
|---|---|
| 寄存器级 `CMD/ARG/RESP` 三元组在哪个基址 | 在 `Cpu` 跑起来后，对 0x30000000–0x3FFFFFFF 与 0xD0000000 段设 `UC_HOOK_MEM_WRITE`，过滤"同一 PC 连续写两个相邻字 + 随后读第三处"的三元组形态；或用 §6.2 的 PC 位图确认 SD 类方法（0x0275xxxx）的入口从未执行，转而从**静态**找它的 `this->dev` 是从哪张表取的 |
| `0x0256F700` 那套访问器绑的是哪个基址 | 运行时在 0x0256FB7C 下断，读 `r0`（=对象）→ `[r0]` 即 MMIO 基址，一次就能定死 |

---

## 5. Q4：文件系统痕迹

### 5.1 MBR / 引导扇区 / BPB 转储（最直接的证据）

[实测] 函数边界 **0x0271F1AC（`push {r4,lr}`）– 0x0271F27C**，逐字段 `add r0,pc,#imm` 取标签 + `bl 0x027073EC`（打印）：
开头的三次打印（0x0271F1B4 / 0x0271F1BC / 0x0271F1C4）取的是池字 0x0271F294 = **0x029E3DCC** 与 0x0271F298 = **0x029E3E10 "exFat Format Parameters"**。

```
0271F1CC  ldr  r0,[r4,#4]
0271F1D0  bl   0x0272D8A4          ; 取 +0x04 字段值（32 位）
0271F1D8  add  r0,pc,#0xbc         ; -> 0x0271F29C "TotalSectorCount      %d"
0271F1E0  ldrb r1,[r4,#0x1c]
0271F1E4  add  r0,pc,#0xcc         ; -> 0x0271F2B8 "SystemID              %d"
0271F1EC  ldrh r1,[r4,#0x1e]
0271F1F0  add  r0,pc,#0xdc         ; -> 0x0271F2D4 "SectorsPerTrack       %d"
0271F1F8  ldrh r1,[r4,#0x20]
0271F1FC  add  r0,pc,#0xec         ; -> 0x0271F2F0 "TotalHeads            %d"
0271F204  ldrh r1,[r4,#0x22]
0271F208  add  r0,pc,#0xfc         ; -> 0x0271F30C "SectorsPerCluster     %d"
0271F210  ldr  r1,[r4,#0x24]
0271F214  add  r0,pc,#0x10c        ; -> 0x0271F328 "PartitionOffsetHi     %d"
0271F21C  ldr  r1,[r4,#0x28]
0271F220  add  r0,pc,#0x11c        ; -> 0x0271F344 "PartitionOffsetLo     %d"
0271F22C  add  r0,pc,#0x12c        ; -> 0x0271F360 "VolumeLengthHi        %d"
0271F238  add  r0,pc,#0x13c        ; -> 0x0271F37C "VolumeLengthLo        %d"
0271F244  add  r0,pc,#0x14c        ; -> 0x0271F398 "FATOffset             %d"
0271F250  add  r0,pc,#0x15c        ; -> 0x0271F3B4 "FATLength             %d"
0271F25C  add  r0,pc,#0x16c        ; -> 0x0271F3D0 "ClusterHeapOffset     %d"
0271F268  add  r0,pc,#0x17c        ; -> 0x0271F3EC "ClusterCount          %d"
0271F270  ldrb r1,[r4,#0x44]
0271F274  add  r0,pc,#0x18c        ; -> 0x0271F408 "FatCount              %d"
```

对象 `r4` 的字段偏移与标签（全部 [实测] 由 `add r0,pc,#imm` 逐条算出）：

| 对象偏移 | 宽度 | 打印标签 |
|---|---|---|
| +0x04 | 32（经 0x0272D8A4 取值） | TotalSectorCount |
| +0x1C | 8 | SystemID |
| +0x1E | 16 | SectorsPerTrack |
| +0x20 | 16 | TotalHeads |
| +0x22 | 16 | SectorsPerCluster |
| +0x24 / +0x28 | 32 | PartitionOffsetHi / Lo |
| +0x2C / +0x30 | 32 | VolumeLengthHi / Lo |
| +0x34 / +0x38 | 32 | FATOffset / FATLength |
| +0x3C / +0x40 | 32 | ClusterHeapOffset / ClusterCount |
| +0x44 | 8 | FatCount |

[推断] 这是"读到的引导扇区已解析成对象，再逐字段 dump"的调试函数；
字段集合同时覆盖 **MBR 分区项（offset/volume length）**、**FAT BPB（sectors/track、heads、sectors/cluster）**
与 **exFAT 引导区（FATOffset/FATLength/ClusterHeapOffset/ClusterCount/FatCount）** 三套格式，
说明一套代码要吃三种引导区。 **【未知】** 该对象字段与原始扇区字节的对应关系（谁解析的）本轮没追。


### 5.2 分区表特征字节 0xAA55

[实测] 全镜像里 `imm == 0xAA55` 的比较/装载共 **7 处**，全部在 FAT 模块内：

`0x02E85CAC  0x02E89168  0x02EBC40C  0x02EBC5BC  0x02EBC610  0x02EBC6F8  0x02EBD4B8`

（用 `movw/mov/cmp` 立即数形式；0x0000AA55 作为 32 位字面量在池里 **0 次**，所以只能这样找。）
匹配到的文件系统串（`FAT12`/`FAT16`/`FAT32` @0x02EBC506/510/518、`EXFAT` @0x02EBD6C1）就在这 7 处附近。

**另一组 `FAT12/16/32` @0x02A79996/9F/A8** 是另一份实现（第二套），地址在 0x02A79xxx，与 0x02EBCxxx 不共享代码。[实测]

### 5.3 "BLOCK.REG 一类的转储名"

- **`BLOCK.REG` 字面串：0 次命中**（`block.reg` 也不存在）。[实测]
- 实际格式是 `IO_<块名>.<寄存器名>.bit.<字段名>`：
  - `IO_PRO`：**100 条**，首条 `IO_PRO.ELF.ELFGV.bit.ELFGV     : %d` @0x024C8984
  - `IO_CHIPTOP`：3 条，如 `[LVS] IO_CHIPTOP.CLKSTOP_B.bit.B2YCKST = 0x%0` @0x0266656C
  - `.bit.` 形式共 **94 条**字符串游程
- 这类名字是"寄存器组的命名空间"，**只有名字没有地址**——把名字映射到地址需要另做（本轮未做）。
- 存储相关的块名：**一个都没有**（`IO_` 前缀的 100 条里没有 mmc/sd/flash 字样）。[实测]

### 5.4 备份/转储文件名

| 串 | 地址 | [推断] |
|---|---|---|
| `C:\SrcY%03d.RAW` / `C:\DstY%03d.RAW` | 0x0267619B 一带 | 相机侧文件名，落在卡上 |
| `C:\KB%03ldDSP.BIN` | 0x02836AE0 | DSP 固件文件 |
| `LOG CAMERA=>SD` | 0x028388DD | 日志/调整数据落到 SD |
| `DSP ADJ DAT CAMERA=>SD` / `SD=>CAMERA` | 0x02838894 / 0x028388AC | 调整数据上下载 |

[实测] 这些串全部**没有** `BLOCK.REG` 形态，也不是 `BLOCK.REG` 的替代品；它们是卡上的**文件名/UI 文案**。

---

## 6. Q5（最重要）：存储初始化在不在"复位 → WFI 空闲"这条已执行路径上？

### 6.1 结论

**不在。**

### 6.2 运行事实（可复现）

```powershell
py -3 _analysis/p5_run2.py   # 跑到 WFI，落 _analysis/p5_bitmap.bin
py -3 _analysis/p5_regs.py   # 再跑一遍，读停下瞬间的寄存器/[fp]
py -3 _analysis/p5_final.py  # 再跑一遍，出完整 MMIO 读写普查
```

| 指标 | 值 |
|---|---|
| 结束指令数 | **3,539,094** |
| stop_reason | `idle-wfi` |
| 结束 PC | **0x022EC460** |
| 控制台 | `"Root\r\n"`（6 字符） |
| journal 记录 | 3,725（其中 3,723 条是 SVC 异常：svc#5 ×10、svc#6 ×3,577、svc#9 ×87、svc#10 ×49；**2 条是未映射访问**：0x30014000、0xFFF6F000） |
| 执行到的指令字 | **82,207**（≈321 KiB，占 16,838,656 B 的 **1.96%**） |
| 执行到的 4 KiB 页 | **520**（170 个连续页段，最低 0x02000000，最高 0x02EC2000） |
| 设备写 | 1,239 次 |
| 中断 | raised=0, taken=0, period=0（**本轮没有配置任何中断源**） |

停下时的寄存器（[实测 `p5_regs.py`]）：

```
PC=022EC460  LR=02151A2C  SP=409F7FF8  CPSR=60000193 (SVC, I=1, F=0)
r11/fp=4030811C   [fp] = 00000000
```

### 6.3 20 个存储相关串的引用点，**0 个执行过**

[实测 `p5_final2.py`]（"引用点"= 用 `ldr` 池或 `add rX,pc,#imm` 取该串地址的那条指令）

| 串 | 串地址 | 引用点 | 是否执行 |
|---|---|---|---|
| `SDIO Revision %02x` | 0x027314CC | 0x0273134C | **否** |
| `CCCR` 表头 | 0x02731480 | 0x02731324 | **否** |
| `SCR Register` 表头 | 0x027597F4 | 0x02759684 | **否** |
| `SCR_STRUCTURE` | 0x0275982C | 0x027596A0 | **否** |
| `1bit bus width` | 0x02759960 | 0x0275972C | **否** |
| `4bit bus width` | 0x0275998C | 0x02759740 | **否** |
| `CID Register` 表头 | 0x02759B7C | 0x02759A78 | **否** |
| `CSD Register` 表头 | 0x02759EDC | 0x02759CA0 | **否** |
| `SendExtCSD_MMC Error!` | 0x0275AC64 | 0x0275AADC | **否** |
| `host:cmd/seq \| card:cmd/seq` | 0x0272F210 | 0x0272F144 | **否** |
| `cmd13 failed! in isdio` | 0x0272F248 | 0x0272F178 | **否** |
| `PartitionOffsetHi` | 0x0271F328 | 0x0271F214 | **否** |
| `FATLength` | 0x0271F3B4 | 0x0271F250 | **否** |
| `exFat Format Parameters` | 0x029E3E10 | 0x0271F1BC | **否** |
| `FAT12/16/32` | 0x02A79996/9F/A8 | 无直接引用 | **否** |
| `FLUCARD_for_PENTAX` | 0x02009088 | 无引用（数据比较串） | **否** |
| `EyeFiCard_RecvResponse timed out` | 0x02E8CE3C | 0x02E8CD88 | **否** |
| `DSP ADJ DAT CAMERA=>SD` | 0x02838894 | 0x02838684 | **否** |
| `DSP_ROM_STORE` | 0x02835B88 | 0x02835804 | **否** |
| `UPDATING DSP FIRMWARE` | 0x0200F17E | 无引用 | **否** |

另外 7 个 0xAA55 校验点（§5.2）**全部未执行**。

> 说明：0x02753000–0x02760000 这一段确实有 **123 / 623** 个函数入口被执行过（[实测]），
> 但它们都是**构造/清零/工具类**函数，例如 0x02753534 是构造函数（`bl 0x0270C384 / 0x0270D180 / 0x0271B618`）、
> 0x02754144 是把一个 0x100 字节结构体清零。**没有一个是上面的存储串使用者。**

### 6.4 全量 MMIO 读写普查（整个 3.54M 指令窗口，无遗漏）

[实测 `p5_final.py`，数据来自 `router.reads`（全局读钩子）与 `router.log`（设备写日志）]

| 段 | 不同地址 | 总读次数 | 备注 |
|---|---|---|---|
| 0x30000000–0x3FFFFFFF | 47 | 148 | 明细如下 |
| 0xD0000000–0xDFFFFFFF | 33 | 91 | 全部是 0xD0000xxx/0xD0001xxx/0xD0002xxx |
| 0xC0000000–0xCFFFFFFF | 22 | 34 | 只有 C600\*/C700\*（图像流水线，§3.4） |
| 0xF0000000–0xFFFFFFFF | 67 | 317 | 时钟 0xF810xxxx、0xF8101xxx 等 |

**0x3xxxxxxx 段实际读到的全部地址**（47 个）：

```
0x30011020 ×4   0x30011050 ×4
0x30012000 ×6   0x30012004 ×6   0x30012014 ×1  0x30012018 ×1  0x3001201C ×6
0x30012024 ×1   0x30012028 ×1   0x3001202C ×6  0x30012034 ×1  0x30012038 ×1  0x3001203C ×5
0x30012044 ×1   0x30012048 ×1   0x3001204C ×5  0x30012058 ×6  0x3001205C ×6
0x30012400 ×2   0x30012404 ×2   0x3001241C ×4  0x3001242C ×4  0x3001243C ×3  0x30012458 ×2  0x3001245C ×2
0x30012800 ×2   0x30012804 ×2   0x3001282C ×1  0x3001283C ×2  0x30012858 ×2  0x3001285C ×2
0x3001406C ×8
0x30070000 ×4   0x30070108 ×2   0x3007010C ×3   0x30070114 ×1  0x30070118 ×5
0x30070308 ×2   0x3007030C ×3   0x30070314 ×1   0x30070318 ×5  0x3007033C ×1
0x30080051 ×2   0x30080054 ×6   0x3008005C ×3   0x3008005D ×8  0x3008005E ×2
```

**从没被碰过的**（尽管代码里有 55/1/1 个访问点）：**0x30018000（HDMI）、0x30020000、0x30030000**；
0xD 段的 **0xD0010000 / 0xD0014000 / 0xD0020000** 也一次没被访问。
0x30014000 这一页只有 **0x3001406C** 一个偏移被读 **8 次**，且该页不在板级映射里（首触触发 `discovery-fill`，journal 里有 1 条记录）。

**设备写日志（1,239 次写，按 4 KiB 块汇总，只列 0x3/0xD 段）** [实测 `p5_wr.py`]：

| 块 | 写次数 |
|---|---|
| 0x30011000 | 16 |
| 0x30012000 | 82 |
| 0x30070000 | 27 |
| 0x30080000 | 28 |
| 0xD0000000 | 3 |
| 0xD0001000 | 36 |
| 0xD0002000 | 206 |

**0x30018000 / 0x30020000 / 0x30030000 / 0xD0010000 / 0xD0014000 / 0xD0020000 全程 0 读 0 写。**

### 6.5 卡在什么条件前

[实测] 结束点的代码形状：

```
02151A18  cmp   r8,#0
02151A1C  bne   0x02151A4C
02151A20  ldr   ip,[fp]        ; fp=0x4030811C
02151A24  cmp   ip,#0
02151A28  bleq  0x022EC460     ; [fp]==0  -> 调 idle
02151A2C  wfi
...
022EC460  wfi                 ; <- 停下这里
022EC464  bx    lr
```

- `[fp] == 0`：调度器取到的"下一个可运行对象"是 0，即**没有可运行任务**。
- `0x022EC460` 本身只是 `wfi; bx lr` —— 一个两指令的"睡到下一个中断"叶子函数，不是死循环。
- 停下时 `CPSR=0x60000193`：**SVC 模式，I=1（IRQ 屏蔽）**、F=0。

**所以条件链是：**

1. 从复位到"Root"打印完，固件只走了 3.54M 条指令、约 321 KiB 代码；
2. 之后进入 T-Kernel 调度器，发现没有可运行任务（`[fp]==0`），调 idle；
3. idle 里执行 `wfi`，等中断；
4. 而**本轮模拟器没有配置任何中断源**（`irq_period=0`，`raised=0`，`taken=0`）——所以 WFI 在模型里就是终点。

**存储初始化没跑，是因为它排在"第一个 tick 之后由任务驱动"的那一侧。**
[推断] 依据：整条启动序列只到"打印 Root + 进入调度空闲"，
所有卡/FS/flash 的日志串引用点都在这条路径之外；
而 SVC 调用统计显示 svc#6（内存分配）被调了 3,577 次、svc#5（10 次）、svc#9（87 次）、svc#10（49 次）——
系统在跑的是"建对象、分配内存"，不是"读卡"。

**要验证这个推断，下一步只需要一件事：给模拟器配一个 tick。**
现成接口在 `k3ii/engine/cpu.py`：`cpu.irq_period = N`、`cpu.irq_number = M`、`cpu.irq_start = K`（不动 k3ii 代码，
只在探针脚本里赋值即可）。配上之后重跑，再看 0x0272F144 / 0x0275AADC / 0x0271F214 这些点是否被执行、
以及 0x3001xxxx/0xD0014xxx 是否首次被读。

---

## 7. 本轮没做完的（明确标注）

1. **【未知】存储控制器的寄存器基址。**
   在我能静态定位并逐条看过访问形态的基址里（§3.2/§3.3），没有任何一个同时具备"CMD/ARG/RESP 三个相邻寄存器"与"4/8 位数据端口"的特征；剩下那些只出现 1 个访问点的基址没有逐个确认。
   查法：① 给模拟器配 tick 重跑（§6.5），看谁首次被访问；② 对 0x0275xxxx 的 SD 类方法做动态 `this->dev` 反查
   （在 0x0275AA94 `bl 0x0256D18C` 处读 `r0`、`[r0]`）。
2. **【未知】0xD0014000 是什么。** 92 个访问点、46 个偏移（+0x100…+0x1xx 连续），
   全部是自动生成的 `ldr r1,[pc,#imm]; str r0,[r1,#off]; bx lr` 存取器（0x025C053C 起，40 字节一对 get/set）。
   它在启动路径上**一次都没被访问**，所以无法用动态证据定性。
   查法：搜 `0x025C0540` 这个函数指针在镜像里的出现点，找到它被塞进哪张虚表/哪张寄存器描述表，表名通常就在附近。
3. **【未知】块读写函数本体**（§4.4）。
4. **【未知】`CFlash*` 这 15 个类对应哪套代码**。
   名字表在 0x020D0xxx，但表项里只有 `[名字][?][0x020D5124]`，我没有把 0x020D03DC / 0x020D0AE0 / 0x020D0FD0 / 0x020D0FD8 这几个反复出现的值解开
   （它们可能是 size / 描述符 / 工厂函数）。查法：把这 4 个值当字面量做 xref，看谁 `ldr` 它们。
5. **【未知】0x30011000 / 0x30014000 两个块**（启动路径上被碰过，但只有 1 次/8 次读）。

---

## 8. 本轮新增脚本与产物（全部只读镜像，未改 `k3ii/`）

| 脚本 | 作用 |
|---|---|
| `_analysis/p5_str.py` `p5_str2.py` `p5_str3.py` `p5_str4.py` `p5_str5.py` `p5_str6.py` | 关键词计数 / 字符串游程 / 分区段 dump |
| `_analysis/p5_index.py` | 全镜像引用索引（ldr-literal + ADR + movw/movt）→ `p5_index.json` |
| `_analysis/p5_acc.py` | 字面量 → 基址 → `[Rn,#imm]` 常量传播 → `p5_acc.json` |
| `_analysis/p5_accq.py` `p5_mktab.py` | 去重排序 / 生成 §3.2 表格 |
| `_analysis/p5_run2.py` | 跑到 WFI：PC 位图 → `p5_bitmap.bin` |
| `_analysis/p5_final.py` | 完整 MMIO 读写普查 |
| `_analysis/p5_final2.py` | 每个存储串的引用点是否执行 |
| `_analysis/p5_regs.py` | 停下瞬间的寄存器 / `[fp]` |
| `_analysis/p5_bl.py` | 全镜像 BL 索引 → `p5_bl.json`（291,108 个调用点 / 42,687 个目标） |
| `_analysis/p5_xref.py` | 通用的"地址 → 池字 → ldr 站点 + 上下文反汇编"工具 |
| `_analysis/p5_vt.py` `p5_rtti.py` `p5_tab.py` `p5_align.py` | RTTI/表结构/对齐命中排查（用于否掉 0xC6000000 的误判） |
| `_analysis/p5_dbg*.py` | 逐点反汇编取证 |

产物：`p5_index.json`、`p5_acc.json`、`p5_bl.json`、`p5_bitmap.bin`、`p5_devlog.json`、`p5_journal_blocks.json`。