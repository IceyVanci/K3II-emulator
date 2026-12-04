# P6 — 显示通路（LVDS/DPU）寄存器面与帧缓冲

工作区 `F:\gfx100s-emulator\pentax` · 镜像 `_analysis/p0_image.bin` · 装载基址 0x02000000 · 长度 0x100F000
约定：**地址 = 0x02000000 + 文件偏移**；文中 `0x024Cxxxx` 一类地址都是镜像内虚拟地址。
方法：capstone 5.0.7 线性反汇编 + 字面量池 / ADR 交叉引用扫描（脚本 `_analysis/p6_*.py`）+ k3ii 全速跑到空闲后对指定地址段加 hook（`_analysis/p6_run1.py`、`p6_run2.py`）。
运行期基线（本轮复现）：`Cpu(img, mode="discovery", with_devices=True).run(max_ins=4000000)` → **ins=3,539,094，stop=idle-wfi，PC=0x022EC460**，与任务书给的一致。

---

## 0. 结论速览

| # | 问题 | 结论 | 置信度 |
|---|---|---|---|
| 1 | 显示相关字面量 | 唯一"显示/视频"寄存器组是 **IO_PRO 块 0x20000000 的 +0x100 子块（CProLvdsUnit）**；另有 IO_B2Y 0x20022000、IO_CHIPTOP 0xD0001000、引脚块 0xD0000000、系统块 0xFFF60000。0x30000000 段与 0xC0000000 段**没有**显示相关块。 | 高（字面量池 + setter + dump 三重证据） |
| 2 | 显示初始化代码 | **0x26C2550**（LVDS 配置主函数）+ **0x26C2C98**（RasterBuffer 尺寸）+ **0x26C1B60**（LVDS 上电/触发开关）。寄存器清单见 §2。 | 高 |
| 3 | 帧缓冲 | LVDS 块里**没有绝对画布地址寄存器**（只有 13/14 bit 的 LHSADD/LHSIZE）；镜像里确有 0x40080000 / 0x40140000 / 0x40180000 / 0x401C0000 / 0x40280000 等固定 DRAM 常量，但**没有一个**属于 LVDS 初始化路径。分辨率常量存在但归属【未知】。 | 中（负结论证据充分，正结论缺） |
| 4 | 是否在"复位→WFI"已执行路径上 | **不在**。3,539,094 条指令里 0x20000100..0x20000130（LVDS 寄存器）**零访问**；初始化函数 0x26C2550 及其调用者 0x266A4xxx **零执行**。只有 IO_PRO+0x004 的 bit0/bit4 在启动早期被置位。 | **高（实测）** |

> ⚠️ **需要修正的一条既有结论**：S2 报告里"主显示链路是 LVDS"这句话，本轮证据不足以支撑"面板输出"的解释。这个固件里的 `CProLvdsUnit` 位于 **IO_PRO 图像处理块**内，与 Gain/Histogram/ChromaticCorrect/AfDetect/RasterBuffer/InputDramSync 同居一室，并行字符串是 `SET_CIS_LVDS_CURRENT`（CIS = 图像传感器），**更像是传感器 / LiveView 的 LVDS 输入接收器**，而不是面板发送器。详见 §6。

---

## 1. 全镜像的"显示相关字面量"

### 1.1 锚点表（每个地址都给出它是怎么来的）

| 名称 | 地址 | 证据链 |
|---|---|---|
| **IO_PRO 块基址** | **0x20000000** | 0x24C5DBC `ldr r4,[pc,#0x390]` → 字面量槽 0x24C6154 → 该字 = 0x20000000；随后 0x24C5DC0 `ldr r1,[r4,#0x100]` 并以 "LVDSTRG -0x%08x" 打印（字符串 0x24C6174，由 0x24C5DC4 的 ADR 指向）。相邻字面量槽 0x24C6158 = 0x20000110（= base+0x110） |
| **IO_PRO.LVDS 子块** | base+0x100 … base+0x170 | dump 函数 0x24C5DB0 顺序读 +0x100 / +0x104 / +0x108 / +0x10C / +0x110(64bit) / +0x118 / +0x11C / +0x120 / +0x128(64bit)；setter 表见 §2.2 |
| **IO_PRO.RasterBuffer** | base+0x200 … base+0x214 | 访问器簇 0x24C4A80 / 0x24C4AA0 / 0x24C4AB4 / 0x24C4AC8 用同一个字面量 0x24C4FE4 = 0x20000000；紧邻 banner `## CProRasterBufferUnit ##` @0x24C4FE9 |
| **IO_PRO.OffsetAfterElf** | base+0x1B00 / +0x1B04 | 0x24C5314 / 0x24C5324 的字面量 0x24C5338=0x20001B00、0x24C533C=0x20001B04；banner 0x24C5341 |
| **IO_B2Y** | **0x20022000** | `CColorProcessDriver::Dump()` @0x2551BAC 的基址字面量 0x2551DD4 = 0x20022000（`ldr r4,[pc,#0x214]` @0x2551BB8） |
| **IO_B2Y.YW** | 0x20022400 | 位监视表 0x26747AC；配套字符串 0x2666538 `IO_B2Y.YWTRG.bit.YWTRG` |
| **IO_CHIPTOP（时钟门控）** | **0xD0001000** | 位监视表 0x26747B4 + 3 个 CLKSTOP_B/D/E 字符串（0x266656C / 0x26665A0 / 0x26665D4）；LVDS 开关函数 0x26C1B90 的字面量 0x26C1620 = 0xD0001000 |
| **引脚 / 系统控制** | **0xD0000000** | LVDS 初始化 0x26C2570 `ldr r7,[pc,#0x324]` → 0x26C289C = 0xD0000000，之后对 **0xD0000008** 做长串读-改-写（2 bit 一组） |
| **系统 / pad 块** | **0xFFF60000** | LVDS 上电函数 0x26C1B88 的字面量 0x26C27BC = 0xFFF60000，写 +0x28 的 bit3 |

### 1.2 字面量池负载统计（只统计 `ldr rX,[pc,#imm]` 真正取到的常量，已排除指令字噪声）

| 值 | 被加载次数 | 首次出现 |
|---|---|---|
| 0x20000000 (IO_PRO) | **273** | 0x24C4998 |
| 0x20020000 | 201 | 0x25B0238 |
| 0x20D40000 | 167 | 0x2306600 |
| 0x20022000 (IO_B2Y) | **115** | 0x254E87C |
| 0x20040000 (ddrreg) | 82 | 0x2020A10 |
| 0x20004000 | 76 | 0x24C6F40 |
| 0x20022400 (B2Y.YW) | 4 | 0x25501C8 |
| 0x20000110 (LVDS DATS) | 12 | 0x24C5778 |
| 0xD0014000 | 92 | 0x24FC74C |
| 0xD0001000 (CHIPTOP) | 52 | 0x20AAC28 |
| 0xD0002000 (GPIO) | 40 | 0x200BF54 |
| 0xD0000000 (引脚) | 9 | 0x202B204 |
| **0x20000100 / 0x20000200 / 0x20000300** | **0** | **从不作为独立字面量出现**——一律 base+imm，所以纯字面量扫描找不到它们 |

### 1.3 按段普查（字面量池视角，节选）

- **0x30000000 段**：0x30018000(56)、0x30070000(27)、0x30020000(18)、0x30080000(13，USIO 控制台)、0x30030000(13)、0x30010000(11)、0x3001201C / 0x3001202C…（0x30012000 通道块）。**全部是串口 / 通道 / 杂项块，没有显示含义**（0x30080000 已由既有报告确认为控制台 USIO）。
- **0xC0000000 段**：0xC0001FD0(26)、0xC0001FE8(12)、0xC0001FF0(12)、0xC0001F00(9)、**0xC0001FFC(7)**（= SRAM 顶部，复位路径第一件事）、0xC3000904(8)、0xC3001210(7)、0xC3001110(7)、0xCB000000(6)、0xC4000000(5)。这些地址的使用者集中在 0x261BE20 / 0x261BE30 这对通用 `读[r0]` / `写[r0]` 小工具（调用点 0x261BE38、0x28BC240 附近），全是"读状态位再判断"的杂项外设，**没有显示块**。
- **0xD0000000 段**：见 1.1。与显示有关的只有 **0xD0001000（IO_CHIPTOP 时钟门控）** 与 **0xD0000000（引脚复用）**。
- **0x20000000 段**：显示相关即 IO_PRO（0x20000000）与 IO_B2Y（0x20022000 / 0x20022400）。

### 1.4 显示相关字符串（全镜像 62876 条字符串里）

| 关键字 | 命中 | 关键样本 |
|---|---|---|
| `[LVS]` | 42 | `[LVS] GetVramReadAddress():0x%08x INDEX:%d`@0x266603A、`[LVS] VSYNC ERROR`@0x267541C、`[LVS] IO_PRO.LVDS.LVDSTRG.bit.LVDSTRG = 0x%08X`@0x2666493 |
| `IO_B2Y.` | **393** | 0x2551DD7 起连续 393 条寄存器名转储表（YRA0 / YRHSIZ / YRVSIZ / PDICTL …） |
| `CDpu` / `DPU` | 6 | `17CDpuDriverFactory`@0x20D1798、`N10CDpuDriver8CDpuPortE`@0x20D97FA、`@@DPU ACCESS conflicted.`@0x2518AF6、`DPU Com TIMEOUT`@0x269AA7C |
| `Display` | 7 | `12CDisplayApex`、`15CDisplayService`、`19CDisplayDataManager`、`22CDisplayServiceFactory`（全在 0x20D1xxx 的类型名表里） |
| `Lcd` | 3 | 只有 `CStatusLcdSSIO` / `CStatusLcdDriver` / `CStatusLcdDriverFactory`（顶部状态 LCD，走 SSIO） |
| `lvds` | 7 | 全部是 CProLvdsUnit 的 dump 名 + `SET_CIS_LVDS_CURRENT`@0x2705EEC |
| `backlight` / `panel` / `bright` / `LCD` | **0** | 全镜像没有背光 / 面板 / 亮度驱动字样 |

### 1.5 位监视表（固件自己给的"块→位"映射）

0x2674794 起是一张 4 字节粒度的小表，结构为 `[block_base, 名字1, 名字2, ...]`：

```
02674798: 20000000  02666494 "IO_PRO.LVDS.LVDSTRG.bit.LVDSTRG"
026747A0: 026664C8 "IO_PRO.RB.RBTRG.bit.RBTRG"
026747A4: 20022000  02666500 "IO_B2Y.YRTRG.bit.YRTRG"
026747AC: 20022400  02666538 "IO_B2Y.YWTRG.bit.YWTRG"
026747B4: D0001000  0266656C "IO_CHIPTOP.CLKSTOP_B.bit.B2YCKST"
026747BC: 026665A0 "IO_CHIPTOP.CLKSTOP_D.bit.HCLK_B2YST"
026747C0: 026665D4 "IO_CHIPTOP.CLKSTOP_E.bit.PCLK_B2YST"
```

即：**IO_PRO 里 LVDS 与 RB 各有一个 trigger 位；B2Y 有 YR / YW 两个 trigger；IO_CHIPTOP 有 B2Y 的 3 个时钟门控**。**具体位号【未知】**——查法：把 0x2666494 起的 7 条字符串回填到使用它们的函数（读数后 `ubfx` / `and` 的位偏移就是位号），或运行期 hook 0xD0001000..0xD0001100 观察读回值。

---

## 2. 显示初始化代码在哪

### 2.1 三个入口

| 入口 | 作用 | 谁调它 |
|---|---|---|
| **0x26C2550** | LVDS 主配置：LVDSCTL1/2、LVDSCLKS、DATS、LHSADD/LHSIZE、SYNCSEL、SELA..P、SAV/EAV/SAB/EAB 全表 + 0xD0000008 引脚复用 | 唯一调用点 **0x266A53C**（在函数 0x266A4D0 内） |
| **0x26C2C98** | 紧跟其后：把 RasterBuffer 的宽/高（w/2）写进 +0x210 / +0x214 | 唯一调用点 **0x266A560**（同一函数） |
| **0x26C1B60** | LVDS 上电 / 断电 + trigger：0xFFF60028 bit3、0xD0001034 bit5、0x20000100 trigger | 多处（LVS 模块内） |

0x26C2550 的调用链往上：0x266A4D0 ← `bl` @0x266B6E4 / @0x26705DC / @0x2672F80（三个都在 0x266xxxx–0x267xxxx 的 LVS 模块内，函数头分别约 0x266B5BC / 0x26703CC / 0x2672CE0）。
**反查函数指针表：0x26C2550、0x266A4D0、0x266B5BC、0x26703CC、0x2672CE0 在 16 MiB 里都没有一个字指向它们** —— 全是 `bl` 直接调用，没有登记到任何任务表 / 回调表。

### 2.2 LVDS 寄存器面（CProLvdsUnit，base = 0x20000000）

字段宽度不是猜的：每个字段都来自一个 5 条指令的小 setter，`bfi` / `ubfx` 的 `#lsb,#width` 就是证据。

| 偏移 | dump 名 | 位域 | 读写 | 证据（setter 地址） |
|---|---|---|---|---|
| +0x100 | **LVDSTRG** | [1:0] 状态机 | R/W | 置 1：0x24C5388 `(x & ~3) | 1`；清 0：0x24C53A0 `x & ~3`；轮询：0x24C53B4 读 [1:0] + 0x24C53C0 `cmp #3 → 1/0` |
| +0x104 | **LVDSCTL1** | [0] / [5:4] / [11:8] / [13:12] / [19:16] / [20] / [24] / [28] | R/W | 0x24C53D0 bfi#0,1；0x24C53F4 bfi#4,2；0x24C5418 bfi#8,4；0x24C543C bfi#12,2；0x24C5460 bfi#16,4；0x24C5484 bfi#20,1；0x24C54A8 orr/bic #0x1000000 (bit24)；0x24C54D4 orr/bic #0x10000000 (bit28) |
| +0x108 | **LVDSCTL2** | [0] / [31:16] | R/W | 0x24C5500 orr/bic #1；0x24C552C bfi#16,16 |
| +0x10C | **LVDSCLKS** | 6 × 2bit @ 0,4,8,12,16,20 | R/W | 0x24C5550 / 5564 / 5578 / 558C / 55A0 / 55B4（bfi #0/#4/#8/#12/#16/#20, 2） |
| +0x110 | **DATS** (DATS00..51) | 64bit，16 × 4bit | R/W | 0x24C5628 bfi#0,4 + `strd`；dump 0x24C5DF0 `ldrd` 后逐 4bit 打印 |
| +0x118 | **LHSADD** | [12:0] 13 bit（先清 0xC003） | R/W | 0x24C5864：先 `movw r0,#0xc003` 再 `bic`，然后 `bfi r1,r2,#0,#0xd` |
| +0x11C | **LHSIZE** | [13:0] 14 bit（先清 0xC003） | R/W | 0x24C5890：同上，bfi #0,#0xe |
| +0x120 | **SYNCSEL** | [5:0] | R/W | 0x24C58BC：`cmp r1,#0 → 0x3F / 0`，bfi #0,6 |
| +0x128 | **SELA..SELP** | 64bit，16 × 3bit | R/W | 0x24C58DC（低 32bit）、0x24C59A8（高 32bit），各 bfi 3bit 递进 |
| +0x130 | **SAV_0..3** | 64bit，4 × 16bit | R/W | 0x24C5A74（`ldrh [r1]` → bfi#0,16；`ldrh [r1,#2]` → bfi#16,16） |
| +0x138 | **EAV_0..3** | 同上 | R/W | 0x24C5AE0 |
| +0x140 | **SAB_0..3** | 同上 | R/W | 0x24C5B4C |
| +0x148 | **EAB_0..3** | 同上 | R/W | 0x24C5BB8；dump 名配对 @0x24C6538 |
| +0x150 | **MSAV_0..3** | 同上 | R/W | 0x24C5C24；@0x24C6574 |
| +0x158 | **MEAV_0..3** | 同上 | R/W | 0x24C5C90；@0x24C65C8 |
| +0x160 | **MSAB_0..3** | 同上 | R/W | 0x24C5CFC；@0x24C661C |
| +0x168 | **MEAB_0..3** | 32bit，2 × 16bit | R/W | 0x24C5D68 |

> `SAV / EAV / SAB / EAB` = ITU-R BT.656 的"有效视频起/止、消隐起/止"嵌入码；`M` 前缀的 4 组是同一套的掩码 / 镜像副本（名字来自固件自己的 dump 字符串，不是我的命名）。

### 2.3 0x26C2550 实际写下去的值（逐条来自 0x26C2580..0x26C2748 的 `mov r1,#imm`）

```
LVDSCTL1: [0]=0 [5:4]=0 [11:8]=1 [13:12]=1 [19:16]=0xE [20]=0 [24]=0 [28]=0
LVDSCTL2: [0]=1 , [31:16]=0xC000
LVDSCLKS: [1:0]=2 [3:2]=0 [5:4]=0 [7:6]=0 [9:8]=0 [11:10]=0
DATS   : 0x110 低 4bit = 8
LHSADD : = 调用方 rect 的第 1 个 u16（0x24E11D8 = ldrh r0,[r0]）
LHSIZE : = 调用方 rect 的第 2 个 u16（0x24E11E0 = ldrh r0,[r0,#2]）
SYNCSEL: [5:0]=0
SELA..P 与 +0x130..+0x168：从 ROM 常量表 0x02A47E1C 拷 8 个 4 字节组进来：
  0x3FFF/0x0000 -> +0x130 ; 0x2000/0x0000 -> +0x138
  0x3FFF/0x0000 -> +0x140 ; 0x2740/0x0000 -> +0x148
  0x3FFF/0x0000 -> +0x150 ; 0x2AC0/0x0000 -> +0x158
  0x3FFF/0x0000 -> +0x160 ; 0x2D80/0x0000 -> +0x168
(0x2000 / 0x2740 / 0x2AC0 / 0x2D80 = 8192 / 10048 / 10944 / 11648，配 0x3FFF 满量程，典型的行内位置阈值)
```

之后 0x26C2724..0x26C2B98 是对 **0xD0000008** 的一长串"读-改-写"，每次动 2 bit：置 0x03000000、清 0x0C000000 后置 0x08000000、置 0x30000000、置 0x3 / 0xC / 0x30 / 0xC0 / 0x300 / 0xC00 / 0x3000 / 0xC000、清 0x30000 后置 0x20000、再置 0xC0000 / 0x300000 / 0xC00000 —— **这是引脚功能选择（pinmux）的写法**（2 bit 一针）。

### 2.4 上电 / 触发序列（0x26C1B60，最干净的一段）

```
使能:   [0xFFF60028] |= 0x08
        [0xD0001034] |= 0x20
        0x24C5388()            ; LVDSTRG = (x & ~3) | 1   <- 启动
        strb r6,[r5,#0x24]     ; 记住状态
禁止:   0x24C53A0()            ; LVDSTRG = x & ~3          <- 停
        [0xD0001034] &= ~0x20
        [0xFFF60028] &= ~0x08
```

---

## 3. 帧缓冲

### 3.1 LVDS 块内没有画布地址

- 全 16 MiB 里 **0x20000100 / 0x20000200 / 0x20000300 从不作为独立字面量出现**（0 次），一律 base+imm，说明这个块的寄存器组是"基址 + 偏移"式的紧凑寄存器堆。
- LVDS 的地址类字段只有 LHSADD（13 bit）与 LHSIZE（14 bit），字段宽度由 `bfi` 掩码硬证；13 bit 装不下任何 0x4xxxxxxx 画布地址，所以**它不是帧基址**，只能是行内偏移 / 长度。初始化时它们被写成调用方 rect 的两个 u16 字段（§2.3）。
- RasterBuffer（base+0x200）只有尺寸：+0x20C 两个 14bit 字段、+0x210 / +0x214 各两个 14bit 字段（0x24C4A80 / 0x24C4AA0 / 0x24C4AB4 / 0x24C4AC8），**没有地址寄存器**。

### 3.2 像素格式：有 16bpp 的硬证据

0x2665C6C 起的 `GetVramReadAddress` 族（字符串 0x266603A，由 0x2665CA8 的 ADR 指向）在 0x2665CD4 做：

```
r0 = mul(width, height)      ; 0x281DAA0 x 0x281DAA8
r5 = r0 << 1                 ; << 1  -> 每像素 2 字节
```

**→ 这块缓冲是 16bpp（RGB565 / YUV422 量级），不是 24 / 32bpp。** 同一函数还带 `C:\Vram%04d.RAW`（0x2666068）的调试落盘，即固件自己把这块叫 "Vram"。

### 3.3 固定 DRAM 常量（0x40000000..0xC0000000）——有，但都不在显示路径上

| 常量 | 引用点 | 用途（实测上下文） |
|---|---|---|
| 0x80080000 | 0x24C4714 | 单个引用，未定位 |
| **0x40080000** | 0x2517A64 / 0x2517AD4 / 0x2517AFC / 0x2517B28 / 0x2539104 | 0x2517A5C 起是 `for 32 字节写 0`、0x2517AFC 起是 `for 0x3000 字节写 0`——清缓冲，不是画布配置 |
| **0x40140000 / 0x40180000 / 0x401C0000** | 0x2598310… / 0x2598BF0… / 0x25994D0… | 三个相邻 0x40000 步长的缓冲区，成组读写（图像缓冲） |
| **0x40280000** | 0x2622254 / 0x2623C54 | 附近是 `memcpy(dst, src, 0x21c0)` |

**没有一个被 §2 的显示初始化路径引用**：0x26C2550 的外部输入只有参数 rect、参数 mode、时序表 0x02A47E1C，以及 0xD0000000 / 0xD0000008 的引脚写。

### 3.4 分辨率 / 步长常量：存在，但归属【未知】

按 u16 相邻对扫描（(w,h) 连写）：

| 地址 | 值 | 备注 |
|---|---|---|
| 0x2A51C00 起 | 1280 / 1280 / 720、736 / 720 / 480 … 成片 | 紧邻 "480p 576p HdmiOutputSet HdmiMenu"(0x2A789EC) → **HDMI 输出模式表** |
| 0x2D1053E | 1280 × 800 | 孤立一对，周边像压缩数据 / 表，未定位使用者 |
| 0x2EED074 | 1024 × 768 | 孤立一对，周边是一串 16bit 参数（0x1D7 / 0x123 / 0x1FF / 0x45 / 0x4C1 …） |
| 0x201A800 | 768 × 1024 | 早期代码区附近 |

- **stride 对齐 0x1000：没找到证据**（没有任何显示寄存器被写成 0x1000 的倍数；3.3 里那几个缓冲区是 0x40000 对齐）。
- 24bpp / 32bpp：**无证据**，只有 16bpp（§3.2）。

> 【未知】这三处分辨率常量是否被显示路径使用。查法：对 0x2D1053E / 0x2EED074 做字面量 / 指针反查（本轮只做了 u16 相邻扫描），或在 0x26C2550 入口 hook 住 `r1` 指向的 rect，dump 出真实 w/h。

---

## 4. 【最重要】这段代码在"复位→WFI"已执行路径上吗？

### 4.1 实测（k3ii，discovery+devices，上限 4,000,000，实际 3,539,094 条）

| 观测 | 结果 |
|---|---|
| 停机 | `ins=3539094 stop=idle-wfi pc=022EC460`（与任务书一致） |
| 0x20000000..0x20000200（IO_PRO / LVDS）访问 | **仅 5 次**：读 0x20000000（pc=0x24E836C）、读 0x20000004（pc=0x24E833C / 0x24E8328）、写 0x20000004 = 0x00000001（pc=0x24E8344）、写 0x20000004 = 0x00000011（pc=0x24E8330）。**0x20000100..0x20000130 一次都没有** |
| 0x20000200..0x20000400（RasterBuffer） | **0 次** |
| 0x20022000..0x20023000（IO_B2Y） | **0 次** |
| 0x26C2400..0x26C3000（LVDS 初始化函数体） | **0 条指令执行** |
| 0x266A400..0x266A600（它的调用者 0x266A4D0） | **0 条指令执行** |
| 0x24C4000..0x24C9000（LVDS 访问器簇） | 只有 3 条指令反复执行：0x24C4974 `ldr r1,[pc,#0x18]` / 0x24C4978 `str r1,[r0]` / 0x24C497C `bx lr`（一个通用的"给对象塞常量指针"设置器，与 LVDS 无关） |
| 0xD0000000..0xD0001000（引脚） | 只有 0xD0000004 被写 0x20（pc=0x254CF04 / 0x254CF0C） |
| IRQ | `raised=0 taken=0`（本轮没开注入，系统停在 idle WFI） |

### 4.2 静态旁证

- 0x26C2550 与它的调用者 0x266A4D0 **没有函数指针表项**（全镜像 0 个字指向它们），只被 `bl` 直接调用，且调用链全部落在 0x266xxxx–0x267xxxx 的 LVS 模块内部。
- 0x26C2550 的参数来自调用方在**栈上现搭的 rect**（0x266A4FC `bl 0x27DB53C` 填栈结构），并读 `[r5+0x9748]` 这个"服务对象"字段 —— 典型的应用层 / 服务层写法，不是启动期固定序列。

### 4.3 结论

**不在。** 这条显示 / LVDS 通路属于 **应用层（LVS / CDisplayService）**，只在 OS 把对应任务调度起来、并且 LVS 收到一帧请求时才会跑。启动到 WFI 的这 3.539M 条指令里，它一次都没被摸到；连它所在模块（0x26C2xxx）都没进过。

> 注意区分"没跑过"和"死代码"：它不是死代码 —— 有完整的调用链（3 个 `bl` 入口）、完整的寄存器访问器族、以及自己的 dump / 诊断字符串。它只是**还没到运行时机**。
> 想在模拟器里把它逼出来：① 先把中断链打通（S2 报告的 L2 / L3 层）让定时器 tick 起来，让 T-Kernel 有任务切换；② 或者直接手动调用 `0x26C1B60(1)` → `0x26C2550(obj, rect, mode)`，看它写下的值是否符合 §2.3 的预期。

---

## 5. 复现方式（脚本都在 `_analysis/`）

| 脚本 | 作用 |
|---|---|
| `p6_census.py` / `p6_lit.py` | 全镜像字面量池普查（按 2 / 3 / C / D / F / DRAM 段分组） |
| `p6_adr3.py` / `p6_ref2.py` | PC 相对（ADR / LDR literal）交叉引用，已修正旋转立即数 |
| `p6_off.py` / `p6_lvwrite.py` | "某基址被写到哪些偏移"的聚合 |
| `p6_setters.py` | 把一串访问器反解成 (基址, 偏移, 位域) 表 —— §2.2 就是它产出的 |
| `p6_run1.py` / `p6_run2.py` | k3ii 跑到 idle-wfi，同时对指定地址段加 CODE / MEM hook —— §4.1 就是它产出的 |

---

## 6. 需要澄清的定性问题：LVDS 是"面板输出"还是"传感器输入"？

这是本轮最值得上报的判断分歧，两方证据都摆出来。

**支持"传感器 / LiveView 输入"**
1. 同一个 IO_PRO 块里的同族单元是 `CProRasterBufferUnit`、`CProGainUnit`、`CProHistgramUnit`、`CProChromaticCorrectUnit`、`CProAfDetectUnit`、`CProInputDramSyncUnit`（banner 地址 0x24C4FE9 / 0x24C74D9 / 0x24C7269 / 0x254E6F5 / 0x2740091 / 0x24C6E95）—— 直方图、增益、色差校正、AF 检测、**Input**DramSync，全是采集侧。
2. 并行字符串 `SET_CIS_LVDS_CURRENT`@0x2705EEC（CIS = CMOS Image Sensor）。
3. `[LVS]` 诊断全部围绕 LiveView：`[LVS] Live View Allocating!`@0x26732E4、`[LVS] WaitForProcess()`、`[LVS] IZA CH0 CLK MACRO`。
4. 初始化后立刻配 RasterBuffer 的 w/2、h/2（0x26C2CE8 / 0x26C2CF8），像 4:2:2 抽取后的写入尺寸。
5. 全镜像 **没有** backlight / panel / brightness / LCD 驱动（§1.4）。

**支持"面板输出"**
1. `SAV / EAV / SAB / EAB` + `SYNCSEL` 是视频消隐 / 同步码，面板接口同样用。
2. 有独立的 trigger（LVDSTRG）与上电序列（0xFFF60028 / 0xD0001034），像"出图开关"。
3. 名字里就是 LVDS，而 LVDS 更常被用来指面板链路。

**本轮判断【推断】**：证据 1–5 更强，**这更像是传感器 / LiveView 的 LVDS 接收器**。真正驱动面板的很可能是：
- **CDpuDriver**（`CDpuDriverFactory` / `CDpuPort`）—— 但它的代码里**没有任何 MMIO 基址字面量**：0x269A5C0..0x269AB00 这段 "DPU Com" 代码是在**逐字节拼命令包**（从 `[r4+0x50..0x5c]` 取字段写进 `[r5+0]..[r5+0xf]`），配 `DPU Com TIMEOUT` / `DPU Com ERROR` / `@@DPU ACCESS conflicted.` —— 也就是 **DPU 走的是命令 / 通信接口，不是内存映射寄存器**（或寄存器在另一个核的地址空间里）；
- 或者顶部状态 LCD 那条独立路径（`CStatusLcdSSIO`，走 SSIO）。
- 【未知】主面板到底由谁驱动：可能是 DSP / 第二核（启动日志里正好有一条 DSP 异常诊断），也可能是 DPU 那侧的固件。查法：① 在 0x269A5C0 的包构造函数下断，dump 包内容看命令字；② 顺 `CDpuDriverFactory` 找到构造出的对象，再找它的方法表；③ 抓 0x2 / 0x3 / 0xC / 0xD 段里所有"非已知块"的写，做差集。

---

## 7. 明确写成【未知】的清单

1. **IO_PRO+0x000 / +0x004 是哪个单元**（启动只碰了 +0x004 的 bit0 / bit4）。查法：0x24E8324 / 0x24E8338 这对 setter 的调用者往上追。
2. **CLKSTOP_B/D/E 的位号**（B2YCKST / HCLK_B2YST / PCLK_B2YST）。查法：见 §1.5 末尾。
3. **LVDS 初始化里 LHSADD / LHSIZE 的语义**（是 x/y 还是 w/h）：参数 rect 由 0x27DB53C 填，需要静态跟进去，或运行期 dump 栈。
4. **三处分辨率常量（1280×800@0x2D1053E、1024×768@0x2EED074、HDMI 表@0x2A51C00）的归属**。
5. **主面板由谁驱动**（§6）。
6. **0x24C5840 / 0x24C5850 / 0x24C5880 读的是哪个对象**（这三处用 `ldrd r0,r1,[r0]`，r0 是调用者传的对象而非 MMIO 基址，可能属于另一层封装）。

---

## 8. 一段话总结

本轮把显示 / LVDS 这条线的寄存器面和可达性都钉死了：固件里唯一的 LVDS 单元是 **CProLvdsUnit，挂在 IO_PRO 块 0x20000000 的 +0x100 偏移**（基址字面量在 0x24C6154，dump 函数 0x24C5DB0，访问器族 0x24C5388–0x24C5D68），寄存器面为 LVDSTRG(+0x100)、LVDSCTL1(+0x104，8 个位域)、LVDSCTL2(+0x108)、LVDSCLKS(+0x10C，6×2bit)、DATS(+0x110，16×4bit)、LHSADD(+0x118，13bit)、LHSIZE(+0x11C，14bit)、SYNCSEL(+0x120，6bit)、SELA..P(+0x128，16×3bit)、以及 +0x130..+0x168 的 8 组 SAV/EAV/SAB/EAB(/M) 16bit 时序分量；初始化入口是 **0x26C2550**（写上述全部寄存器，并从 ROM 表 0x02A47E1C 灌入 0x3FFF / 0x2000 / 0x2740 / 0x2AC0 / 0x2D80 这套阈值，末尾对 **0xD0000008** 做整串 2bit 引脚复用），另有 **0x26C2C98** 配 RasterBuffer 尺寸、**0x26C1B60** 做"0xFFF60028 bit3 + 0xD0001034 bit5 + LVDSTRG trigger"的上电开关；**帧缓冲方面没有任何绝对画布地址进入这条路径**（LHSADD/LHSIZE 只有 13/14 bit，RasterBuffer 只有 14bit 尺寸字段；Vram 那条调试路径按 width*height*2 计算，说明是 16bpp；0x40080000 / 0x4014~0x401C0000 / 0x40280000 这些固定 DRAM 常量都属别的用途，1280×800@0x2D1053E、1024×768@0x2EED074 与 HDMI 模式表@0x2A51C00 是否参与【未知】）；**最关键的可达性结论是：不在"复位→WFI"这条已执行路径上** —— k3ii 跑满 3,539,094 条指令停在 0x022EC460 idle-wfi 期间，0x20000100..0x20000130 零访问、0x20000200..0x20000400 零访问、0x20022000 段零访问，0x26C2400..0x26C3000 与调用者 0x266A400..0x266A600 都是零执行，唯一碰到 IO_PRO 的是启动早期对 +0x004 置 bit0/bit4 的两个 setter（0x24E8324 / 0x24E8338），而且 0x26C2550 及其调用者全镜像没有任何函数指针表项、只被 LVS 模块内部三条 `bl` 直接调用 —— 它是应用层（LVS / CDisplayService）代码，要等 OS 任务调度后才会跑；顺带发现一条需要修正的认识：这个 LVDS 单元与 Gain/Histogram/ChromaticCorrect/AfDetect/InputDramSync 同居 IO_PRO，并挂着 `SET_CIS_LVDS_CURRENT` 字符串，**更像传感器 / LiveView 的 LVDS 输入接收器而不是面板发送器**，真正的面板驱动（CDpuDriver）在本镜像里看不到任何 MMIO 基址、只看到逐字节拼命令包和 "DPU Com TIMEOUT / ERROR"，主面板究竟由谁驱动仍是【未知】，需要按 §6 的办法继续追。
