# S2 — K-3 II 固件"外设需求面"普查

对象：`_research/k3ii_decoded.bin`
【实测】size = 16,838,656 B (16.06 MiB)，装载基址 0x02000000，全镜像字节熵 5.758 bit/B，零字节占比 20.9%，对齐 32 位字数 4,209,664。
【实测】镜像 0x000 起是 ARM 异常向量表：8 个 `0xE59FF018`（ldr pc,[pc,#0x18]），0x020 起的字面量池含 `0x02000200`（= 题述复位入口）、`0x022EC154`、`0x022EC204`、`0x022EC27C`、`0x022EC28C`、`0x022EC2C0`、`0x022EC29C`。复位入口 0x02000200 与题述一致，得到二次确认。【实测（偏移）／语义解出为推断】
镜像字符串含 "PENTAX K-3 II"、"Version 1.12      "、"Copyright (C) RICOH IMAGING COMPANY, LTD."。【实测】

复现命令（全部在本目录可直接重跑）：

```
node _analysis/census.mjs _research/k3ii_decoded.bin --base 0x02000000     # 官方普查
node _analysis/s2_surface.mjs _research/k3ii_decoded.bin 0x02000000       # 本文 §1 §2 §3 §6 §7
node _analysis/s2_deep.mjs    _research/k3ii_decoded.bin 0x02000000       # 本文 §4 §5
node _analysis/s2_code.mjs    _research/k3ii_decoded.bin 0x02000000       # 本文 §0 §1 的代码/数据定性
```

---

## 0. 先说结论：官方普查的 top-40 **不是**外设清单

这是本文最重要的一条，必须先讲，否则后面整张表会被误读。

【实测】按 census 的规则（值落在 0x20000000–0x3FFFFFFF / 0xC0000000–0xD0FFFFFF / 0xF0000000–0xFFFFEFFF，排除落在镜像内、纯 ASCII、4 字节全同、未对齐）共得到 **84,888 次命中，散布在 7,853 个不同的 64 KiB 页**上。这三个区间总共只有 16,640 个 64 KiB 页，也就是说 **47% 的页"看起来像 MMIO"**。真实 SoC 不可能有一万多个外设页。

【实测】用 ARM 特征指令给每个 64 KiB 块定性（判据：块内出现 `BX LR`（掩码 `0x0FFFFFFF==0x012FFF1E`）≥20 次，或半字 `0x4770` ≥60 次 → 代码块）：
- 全镜像 `BX LR` 32,644 次；半字 `0x4770` 仅 100 次 → **本镜像基本是 ARM 态，不是 Thumb-2**（这也解释了为什么 Thumb-2 的 MOVW/MOVT 扫描只配到 1 对）。
- 代码块 112 个（7,168 KiB，占镜像 43.6%），数据块 132 个（8,448 KiB，51.4%），未定 13 个。
- **MMIO 候选命中里，只有 9,444 次（11.1%）落在代码块内；74,894 次（88.2%）落在数据块内。**

【实测】命中最密集的 18 个 64 KiB 块全部位于文件 0xBA0000–0xD30000（约 1.66 MiB），这些块的 `BX LR` 计数为 0。该区段字节直方图：`00` 12.5%、`01` 7.2%、`02` 4.3%、`03` 3.3%、`32` 3.2%、`0C` 3.0%、`D0` 2.9%、`80` 2.8%，高频 16 位字为 `0x0100`×46,308、`0x0200`×21,286、`0x0300`×13,463、`0x3234`×12,041、`0xC8D0`×9,432、`0xA80C`×9,232。这是一个高度规整的**数据表区**（每 4 字节里大量是 0x100/0x200/0x300 这种步进值），不是驱动代码。
【推断】该区段更像"按 0x100 步进的记录/查找表（LUT、系数、字形、测试图案之类）"，具体是什么**未知**——但这不影响结论：它贡献了 top-40 里绝大多数命中，且不是外设访问。

**因此：top-40 表只能当"嫌疑名单"，不能当"外设清单"。真正可采信的外设证据是 §2 的基线地址直查 + §4 的类名表。**

---

## 1. MMIO 候选页 top-40（census 原始排序）＋基线标注

列说明：hits=命中次数；dist=该页不同值个数；top3=页内最高频值；首现=该页最高频值在文件中的首次出现偏移（仅对我实测过的 12 个值给数，其余标【未知】）；定性=该偏移所在 64 KiB 块的代码/数据判定。

| # | 页 | hits | dist | top3 (value×count) | 与基线文档吻合 | 首现/定性 |
|---|----|------|------|--------------------|----------------|-----------|
| 1 | 0x32340000 | 2832 | 122 | 0x32340100×413 0x3234AA0C×373 0x32340204×285 | 否 | 0xBA00B0 / 数据块 |
| 2 | 0xD0080000 | 2753 | 55 | 0xD0080200×701 0xD0080100×663 0xD0080400×512 | 否 | 0xBA00C4 / 数据块 |
| 3 | 0xCAD00000 | 1834 | 76 | 0xCAD00804×394 0xCAD00100×224 0xCAD008A0×185 | 否 | 0xBA010C / 数据块 |
| 4 | 0x2A030000 | 1692 | 89 | 0x2A030200×387 0x2A030100×384 0x2A030400×332 | 否 | 0xBAB1C4 / 数据块 |
| 5 | 0x34020000 | 1626 | 81 | 0x34020100×479 0x34020400×308 0x3402A80C×242 | 否 | 0xBA356C / 数据块 |
| 6 | 0x2A430000 | 1287 | 49 | 0x2A432304×269 0x2A4323A8×227 0x2A4323A0×186 | 否 | 0xBA000C / 数据块 |
| 7 | 0xC8D00000 | 1128 | 84 | 0xC8D00100×298 0xC8D0C8D0×121 0xC8D008A0×91 | 否 | 0xBAC82C / 数据块 |
| 8 | 0x308F0000 | 1086 | 6 | 0x308FF100×941 0x308FF104×118 0x308FF108×22 | 否（**近** 0x30080000 USIO，不同页） | 0x424C0 / **代码块** |
| 9 | 0xD0A80000 | 835 | 30 | 0xD0A83234×489 0xD0A80100×68 0xD0A8800C×30 | 否 | 0xBAF5B8 / 数据块 |
| 10 | 0x32010000 | 774 | 48 | 0x32010034×164 0x32010040×161 0x320100D0×145 | 否 | 0xBA1B2C / 数据块 |
| 11 | 0xCA000000 | 668 | 31 | 0xCA000004×190 0xCA000008×168 0xCA000010×91 | 否 | 0x646EC / **代码块** |
| 12 | 0x32020000 | 664 | 42 | 0x320200D0×153 0x32020034×132 0x32020040×120 | 否 | 0xBAB680 / 数据块 |
| 13 | 0x23A00000 | 642 | 72 | 0x23A03234×205 0x23A00000×78 0x23A03204×62 | 否 | 【未知】 |
| 14 | 0x20020000 | 615 | 359 | 0x200200A0×36 0x20020028×33 0x20020080×20 | 邻域（DDR 0x20050000 / DDR-PHY 0x20060000 在 0x2005/0x2006 页，**不同页**） | 【未知】 |
| 15 | 0xD0880000 | 564 | 18 | 0xD088CAD0×469 0xD088CA40×22 0xD088CAA0×14 | 否 | 【未知】 |
| 16 | 0x21010000 | 563 | 62 | 0x21010040×57 0x21010200×51 0x21010080×40 | 否 | 【未知】 |
| 17 | 0x34320000 | 552 | 46 | 0x34320100×101 0x34320500×80 0x34320200×71 | 否 | 【未知】 |
| 18 | 0x20430000 | 548 | 42 | 0x2043830C×71 0x20430320×68 0x204323A0×65 | 否 | 【未知】 |
| 19 | 0xFFFF0000 | 547 | 59 | 0xFFFF8000×282 0xFFFF0000×70 0xFFFF3838×29 | 否（EXIU 在 0xFFF60000 页，IPCU 在 0xFFF50000 页） | 【未知】 |
| 20 | 0x23010000 | 523 | 24 | 0x230100A0×151 0x230100A8×138 0x23010080×54 | 否 | 【未知】 |
| 21 | 0xD0010000 | 521 | 76 | 0xD0010020×89 0xD00100C8×87 0xD0010080×82 | 否 | 【未知】 |
| 22 | 0xD0C80000 | 518 | 37 | 0xD0C8D008×128 0xD0C8D0C8×78 0xD0C80100×65 | 否 | 【未知】 |
| 23 | 0x32D00000 | 504 | 63 | 0x32D00100×73 0x32D0C8D0×52 0x32D0800C×36 | 否 | 【未知】 |
| 24 | 0x34A20000 | 496 | 24 | 0x34A23234×291 0x34A20100×33 0x34A23204×29 | 否 | 【未知】 |
| 25 | 0x20030000 | 475 | 75 | 0x20030100×77 0x20030200×31 0x200300A0×28 | 邻域（同 #14） | 【未知】 |
| 26 | 0x20010000 | 457 | 57 | 0x200100A0×91 0x20010028×57 0x20010080×55 | 邻域（同 #14） | 【未知】 |
| 27 | 0x34010000 | 439 | 24 | 0x340100C8×110 0x34010020×89 0x34010080×77 | 否 | 【未知】 |
| 28 | **0xD0000000** | 420 | 187 | **0xD0002000×22** 0xD0001000×21 0xD0000000×10 | **是 — GPIO 0xD0002000（精确页）** | 0xC404 / 代码块（boot 区） |
| 29 | 0x28800000 | 413 | 46 | 0x28800100×107 0x28800400×82 0x28800200×57 | 否 | 【未知】 |
| 30 | 0x30010000 | 406 | 191 | 0x30010000×9 0x3001282C×5 0x3001201C×4 | 邻域（USIO 在 0x3008 页，**不同页**） | 【未知】 |
| 31 | 0xD0320000 | 406 | 63 | 0xD0320100×89 0xD032B40C×48 0xD0320200×39 | 否 | 【未知】 |
| 32 | 0x23040000 | 402 | 24 | 0x230400A0×286 0x23040050×31 0x23040100×14 | 否 | 【未知】 |
| 33 | 0x34820000 | 399 | 18 | 0x3482CAD0×317 0x3482CA04×20 0x3482CAA0×10 | 否 | 【未知】 |
| 34 | 0x23030000 | 393 | 62 | 0x23030100×89 0x23030400×74 0x23030200×42 | 否 | 【未知】 |
| 35 | 0x28320000 | 391 | 42 | 0x28320100×81 0x2832D020×69 0x2832D0C8×27 | 否 | 【未知】 |
| 36 | 0xC8010000 | 379 | 24 | 0xC8010034×141 0xC80100D0×83 0xC8010040×60 | 邻域（SRAM 0xC0000000 在 0xC000 页，**不同页**） | 【未知】 |
| 37 | 0x20040000 | 365 | 100 | 0x200400A0×74 0x20040100×41 0x20040200×24 | 邻域（同 #14） | 【未知】 |
| 38 | 0xD0200000 | 358 | 41 | 0xD0200100×98 0xD020A80C×42 0xD0200300×41 | 否 | 【未知】 |
| 39 | 0x32030000 | 353 | 25 | 0x320300D0×90 0x32030034×88 0x32030040×69 | 否 | 【未知】 |
| 40 | 0x28190000 | 352 | 79 | 0x28190100×81 0x28193404×47 0x28196808×26 | 否 | 【未知】 |

【实测】页数分布：命中 ≥6 的页 1,704 个；≥20 的 522 个；≥100 的 117 个。
【实测】top-40 里**只有 1 个**（#28，0xD0000000）与基线文档地址精确同页。

### 1.1 基线 7 个地址的直查（比"页排行"更可靠的证据）

| 名称 | 地址 | 4 字节 LE 精确字面量次数 | 同页(高16位)值总数 | 首次出现（文件偏移→VA） |
|------|------|--------------------------|--------------------|--------------------------|
| GPIO | 0xD0002000 | **22** | 442 | 0x0C404 → 0x0200C404 |
| DDR | 0x20050000 | **5** | 223 | 0x1F3D4 → 0x0201F3D4 |
| DDR-PHY | 0x20060000 | **7** | 167 | 0x2133C → 0x0202133C |
| SRAM | 0xC0000000 | **5** | 128 | 0x08850 → 0x02008850 |
| EXIU | 0xFFF6F000 | **2** | 58 | 0x2E600 → 0x0202E600 |
| USIO | 0x30080000 | **7** | 23 | 0x277C0 → 0x020277C0 |
| IPCU | 0xFFF50000 | **17** | 48 | 0x27DD4 → 0x02027DD4 |

【实测】7 个基线地址的首次出现全部落在文件 0x08850–0x2E600，即 **镜像前 190 KiB（0x02000000–0x0202E600）**，也就是向量表＋boot/早期初始化区。
【推断】这 7 个地址属于"上电早期即被访问"的块：GPIO、SRAM、DDR 控制器、DDR-PHY、USIO、IPCU、EXIU。这是本报告里对"启动必需"最硬的一条证据。
【未知】它们各自的寄存器偏移语义（我只知道"这个 4 字节值在镜像里作为字面量出现了 N 次"，**不**断言它对应哪个寄存器/位域）。

> 注意一个方法学坑：ARM 用 `MOVW/MOVT` 成对加载 32 位常量时，完整的 32 位值**不会**以连续 4 字节形式出现，所以纯字节扫描会系统性漏掉一部分地址。我做了补扫：【实测】全镜像 MOVW 模式字 44,078 个，配成 MOVW/MOVT 对 280 对，其中落到 MMIO 的仅 77 个；这些 77 个分布在 0xC0010000(15)、0x34000000(13)、0x31000000(10)、0x33010000(4)、0x36010000(3)、0x33200000(3)、0x33030000(3) 等页，**与 top-40 零重叠**。说明 top-40 里的高频页几乎都不是"代码里物化的基址"。
> 【未完成】这 77 个值没有逐个做上下文确认（时间原因），但它们的量级（77 次）足以说明：真正被代码直接物化的 MMIO 基址很少。

---

## 2. 类名清单 → 设备分类

方法：镜像内有一张 GCC typeinfo 名表（`<长度><名字>` 格式，如 `22CElectronicDialService`）。【实测】按"数字前缀 == 其后名字长度"校验，提取到 **758 个不同名字**；census 的另一套正则（后缀匹配）另给出 224 个不同类名、其中 38 个 `*Driver`、33 个 `*Service`、49 个 `*Factory`、78 个 `*Info`。

"依据"一栏**全部是推断**（按类名字面含义），不是从代码语义得到的。

### 2.1 启动类（boot-critical）

| 类名（实测存在） | 归类 | 依据（推断） |
|---|---|---|
| `CGPIODriver` / `CGPIODriverFactory` | GPIO | 名字含 GPIO；且有 0xD0002000 早现字面量（§1.1） |
| `CExternalInterruptDriver` | 中断/外部中断 | "External Interrupt"；对应 EXIU 0xFFF6F000 早现 |
| `CInterruptDriverFactory` / `CInterruptChainBase` / `CInterruptMultipleChainBase` / `IInterruptChain` | 中断(GIC/链式) | 4 个"链"相关类 → 中断是分层链式的，不是单层向量 |
| `C32bitReloadTimerDriver` / `CCoreReloadTimerDriver` / `CGPTimerDriver` / `CPwmTimerInterruptDriver` | timer | 4 个 timer 驱动共存（32bit reload / core reload / GP / PWM-int） |
| `CCyclicTimer` / `CAlarmTimer` / `CTimerDriverBase` / `CTimerDriverFactory` / `CCoreTimerService` | timer 服务层 | T-Kernel 周期/闹钟定时 |
| `CDmaControlDriver` / `CXdmaControlDriver` | DMA | 两个 DMA 控制器（普通 + XDMA） |
| `CFlashMemoryDriver` / `CFlashDataManager` / `CFlashCommunicationDriver` / `CExtFlashDriverFactory` / `CFlashInternal` | flash/eMMC | "FlashMemory" + 字符串 `SendExtCSD_MMC Error!`（ExtCSD 是 eMMC 特有概念，**推断**） |
| `CI2CBusDriver` / `CSIODriver` / `CSoftSIODriver` | 串行总线 | I2C / SIO / 软件 SIO（软件 SIO 说明有 bit-bang 路径） |
| `CAdConverterDriver` / `CAdConverterDriverFactory` | ADC/电源监测 | A/D 转换 |
| `CPowerManager` / `CPowerHoldService` | 电源 | 电源保持/管理 |
| `CCoreCommunicationDriver` / `CCoreCommunicationService` / `CMailBoxTask` / `CCoreComInstructionService` | 核间通信 | "Core Communication" + "MailBox" → 多核/协处理器通信（与 IPCU/EXIU 早现吻合，**推断**） |
| `CSharedMemoryDriver` | 共享内存 | 与核间通信配套 |
| — clock/PLL | **未见独立 Clock 类** | 【未知】时钟很可能被 `CGPIODriver`/`CClockControl` 之类吸收，或名字不含上述后缀；`CLKSTOP_B/D/E` 只出现在调试串里 |

### 2.2 交互类（menu/button）

| 类名（实测存在） | 归类 | 依据（推断） |
|---|---|---|
| `CDisplayService` / `CDisplayServiceFactory` / `CDisplayDataManager` | display 主服务 | "Display" 服务层 |
| `CDisplayApex` / `CDisplayMode` | display 模式/参数 | Apex=顶点/显示参数（字面推断） |
| `CDpuDriver` / `CDpuDriverFactory` / `CDpuPort` | 显示控制器(DPU) | "DPU" 通常指 Display Processing Unit（**推断**） |
| `CStatusLcdDriver` / `CStatusLcdDriverFactory` / `CStatusLcdSSIO` | 顶部状态 LCD | "Status LCD" + 走 SSIO → 肩屏/顶屏，与主屏分离 |
| `COperationButton` | button | 字符串 `16COperationButton` 实录 |
| `CElectronicDialService` / `CElectronicDialSingle` / `COperationDial` | 电子转盘/拨盘 | 字符串 `N22CElectronicDialService21CElectronicDialSingleE` 实录 |
| `CSwitchService` / `CSwitchInformationService` / `CSwitchInfo` / `ISwitch` / `INotifySwitch` / `CMatrixSwitchService` | switch/按键矩阵 | "MatrixSwitch" → 按键矩阵扫描（**推断**） |
| `CRemoconService` | 遥控 | "Remocon"=remote control |
| `CHiSpeedShutterInfo` | 快门 | 快门时序信息 |
| — touch | **0 命中** | 【实测】`touch` 大小写不敏感 0 次 → 该机型无触摸（与 K-3 II 无触屏一致，**推断**） |
| — GUI/Win | 弱证据 | `[Err]CGuiAlignCanvas::%s()`、`(Scheduler Gui)`、`## CWindow %d ##`、`GuiInformationTable` |

### 2.3 其它（对"要不要模拟"很关键）

| 类名 | 归类 | 依据（推断） |
|---|---|---|
| `CMultipleImageProcess1DLoaderDriver`、`…Affine`、`…Blend`、`…CacheFlow`、`…Csc`、`…FreeRect`、`…Gpc`、`…Lut`、`…Monitor`、`…Spf`、`…Store`、`CMultipleImageProcessDriver` | 图像处理流水线（11 个子块 + 1 个总控） | census 实测 38 个 `*Driver` 中这 12 个同前缀；1DLoader/Affine/Blend/CSC/LUT/Store 是典型 2D 合成流水线阶段（**推断**） |
| `CPreProcessDriver` / `CColorProcessDriver` / `CRawCodecDriver` / `CColorInterpolationDriver` | RAW/色彩处理 | 名字自述 |
| `CLensDriver` / `CLensService` / `CAfDriver` 家族（实测 132 个 Af/Lens/Sr 名字） | 镜头/AF/SR | 数量巨大（132 个），含 `CAfSensor`、`CAfMotor`、`CSrHallInfo`（SR=机身防抖，**推断**） |
| `CFlashCommunicationDriver2` / `CFlashDataManager2` | flash（第二套） | 带 "2" 后缀的并行实现 |
| `CAudioService` | 音频 | 快门音/提示音 |
| `CUdcDriver` | USB device controller | "UDC"（**推断**） |
| `CGpsCommunicationDriver` / `CGpsDataManager` | GPS | 名字自述 |
| `CHotshoeCommunication` | 热靴 | 名字自述 |

【实测】类名后缀分布：Info 78、Factory 49、Driver 38、Service 33、Base 11、Data 7、Manager 6、Task 1、Control 1。

---

## 3. 关键字命中统计（含上下文样本）

### 3.1 任务指定关键字（区分大小写，与 census 口径一致）

| 关键字 | 命中 | 说明 |
|---|---|---|
| `LCD` | **0** | 16 MB 里连一次全大写 LCD 都没有 |
| `LCDC` | **0** | 无 LCDC 控制器名 |
| `DST` | 5 | 全部是 `RBHDSTP`/`LVDSTRG` 的子串或 `DstY` 文件名 |
| `VGlite` | **0** | 无 |
| `vg_lite` | **0** | 无 |
| `OpenVG` | **0** | 无 |
| `panel` | **0** | 无 |
| `backlight` / `BackLight` | **0** | 无 |
| `Menu` | 6 | `Development Menu1..5`、`HdmiMenu` |
| `MENU` | 12 | 见样本 |
| `Button` | 1 | `16COperationButton`（在 typeinfo 表里） |
| `ElectronicDial` | 3 | 全部在 typeinfo 表 |
| `Switch` | 71 | `SwitchTestMode`×16、`SwitchDown`×8、`SwitchUp`×8 |
| `KeyCode` | **0** | 无 |
| `GUI` | 1 | `ENABLE_PHASE_CTL_GUI`（调试开关名） |
| `Win` | 4 | `[PrePro Window]`、`## CWindow %d ##` |
| `Frame` | 6 | `CProFrameObCorrectUnit`、`FrameRate`、`Dark Frame Ms` |

### 3.2 大小写不敏感（更能反映真实用词）

`lcd` 5（`CStatusLcdDriver` 家族 4 个 + 1 处二进制噪声）、`lvds` **9**、`dst` 13、`display` 11、`menu` 18、`button` 1、`switch` 73、`dial` 4、`key` 22、`win` 7、`frame` 10、`gui` 4、`vglite/vg_lite/openvg/panel/backlight/keycode/touch` 全部 **0**。

**判断【推断】：这台机器的主显示链路叫 LVDS（不是 LCD/LCDC/panel），UI 层不是 VG-Lite/OpenVG，也没有 touch。菜单/按键面应该按"LVDS + DPU + 状态LCD + 开关矩阵 + 电子转盘"建模。**

### 3.3 上下文样本（实录，`|` 为命中位置附近裁切）

```
lvds   @0x04C6164 (0x024C6164): "## CProLvdsUnit ##   LVDSTRG -0x%08x   LVDSCTL1 0x%08x"
lvds   @0x04C61B0 (0x024C61B0): "LVDSCTL2 0x%08x   LVDSCLKS 0x%08x   DATS00 --0x%08x   DATS01 --0x%08x"
lvds   @0x0705EF4 (0x02705EF4): "SET_CIS_LVDS_CURRENT   CAPTURE_ALL_PIXEL  CIS_READOUT_UP..."
dst    @0x06761BB (0x026761BB): "C:\SrcY%03d.RAW  C:\DstY%03d.RAW  [LVS] BeginResizeRotate() END"
dst    @0x04C501F (0x024C501F): "RBTRG -----0x%08x  RBHDSTP ---0x%08x  SLUSSTRT_0 0x%08x"
menu   @0x05C9E41 (0x025C9E41): "PINT OFFSET: %6ld   [MENU] Exit"
menu   @0x08388DD (0x028388DD): "LOG CAMERA=>SD  [MENU]  Cancel  [OK]   OK  COMPLETE  ERROR"
menu   @0x0A789EC (0x02A789EC): "480p 576p HdmiOutputSet HdmiMenu DEBUG MODE DISABLE Switch Test Icon Test"
switch @0x047D6DE (0x0247D6DE): "[CSwitchTestMode]HandleSwitchDown (eUiSwitchId_4wUpLeft)"
switch @0x00D1392 (0x020D1392): "13CSrFinderInfo 13INotifySwitch 14CAdDataService 14CAeDataManager"
frame  @0x04E7670 (0x024E7670): "## CProFrameObCorrectUnit %d ##   OBFTRG ---0x%08x"
win    @0x0740CD2 (0x02740CD2): "## CWindow %d ##  AFWINCTL 0x%08x   AFCLVGE -0x%08x"
gui    @0x06CB922 (0x026CB922): "[Err]CGuiAlignCanvas::%s() Invalid argument[%d]"
key    @0x0783C68 (0x02783C68): "function is not registerd!   Key%02d :  %c  Value%02d :"
```

【实测】固件自带"寄存器转储"格式串，能直接读到块名与寄存器名（**这是名字，不是地址；我不给它编地址**）：
- `[LVS] IO_PRO.RB.RBTRG.bit.RBTRG`、`IO_PRO.LVDS.LVDSTRG.bit.LVDSTRG`（`IO_PRO` 块下 2 个）
- `IO_CHIPTOP.CLKSTOP_B.bit.B2YCKST`、`CLKSTOP_D.bit.HCLK_B2YST`、`CLKSTOP_E.bit.PCLK_B2YST`（`IO_CHIPTOP` 块下 3 个）
- `IO_B2Y.YRTRG.bit.YRTRG`、`IO_B2Y.YWTRG.bit.YWTRG`（`IO_B2Y` 块下 2 个）
- 另有非 `[TAG] BLOCK.REG` 形式的转储名：`1DLOADER.LDLTOPCNF0/1`、`AFWINCTL`、`AFCLVGE`、`OBFTRG`、`LVDSTRG/LVDSCTL1/LVDSCTL2/LVDSCLKS/DATS00/DATS01`、`SLUSSTRT_0/1`、`RBTRG/RBHDSTP`。
【推断】"IO_PRO / IO_CHIPTOP / IO_B2Y" 是三个寄存器组的命名空间，说明固件作者把 SoC 外设按这三组划分；B2Y 疑似 Bus-to-Y(UV) 色彩通路（**纯字面推断，未经证实**）。
【未完成】没有把这 7 个 `BLOCK.REG` 名映射到任何地址——这一步需要反汇编定位使用点，本轮未做。

---

## 4. "菜单第一帧出现前，必须成功通信的硬件块有几个？"

### 4.1 数字

- **下界 6**（能跑起来的最小集合）
- **点估计 11–13**（我的判断：第一帧之前真正必须"应答正确"的块）
- **上界 18**（把 DMA、核间、音频、USB、GPS 都算进来且全部严格校验时的上限）

### 4.2 推理链

分层给，每层给"为什么不能纯打桩"：

| 层 | 块 | 是否必须 | 依据 |
|---|---|---|---|
| L0 | CPU 核 + MMU/Cache（非外设） | 必须 | 【实测】&#8203;0x02000200 起就是 CP15 操作序列（`0xEE100F10`、`0xEE110F50`、`0xEE010F50`、`0xEEE80A10`、`0xE3A00101`）＋ 一段"读 ID 后比较、不等则 `BNE` 跳走"（0x02000200–0x0200022C：`LDR/STR`→`AND`→`LDR`→`CMP`→`BNE +0x7C`）。**这段不满足就会走错误分支**，无法打桩。 |
| L1 | DDR 控制器 0x20050000 + DDR-PHY 0x20060000 | 必须（2 块） | 【实测】两地址字面量各 5/7 次，首现 0x0201F3D4 / 0x0202133C（早期）。【推断】DDR 初始化要轮询"就绪"位，返回值必须收敛，打桩只能给"永远就绪"。 |
| L2 | GIC / 外部中断（EXIU 0xFFF6F000） | 必须（1–2 块） | 【实测】`CInterruptMultipleChainBase` 等 6 个中断类；EXIU 字面量 2 次、首现 0x0202E600。T-Kernel 靠中断驱动调度，纯空实现会卡死在等中断。 |
| L3 | 一个系统定时器（GP/Reload/Cyclic 任一） | 必须（1 块） | 【实测】4 个 timer 驱动类；T-Kernel 需要 tick。 |
| L4 | 启动介质（eMMC/flash） | 必须（1 块） | 【实测】`CFlashMemoryDriver`＋字符串 `SendExtCSD_MMC Error!`；无此则无法把应用/资源读进来。 |
| L5 | 时钟/复位控制（`IO_CHIPTOP.CLKSTOP_*`） | 必须（1 块） | 【实测】调试串里 3 个 `CLKSTOP_*.bit.*`；【推断】门控不开，下游块读回全 0/总线挂死。 |
| L6 | GPIO 0xD0002000 | 必须（1 块） | 【实测】字面量 22 次（全镜像最高频的基线地址）；【推断】多为板级 strap/电源使能，读回值会影响分支。 |
| L7 | IPCU 0xFFF50000 + 核间邮箱 | 很可能必须（1–2 块） | 【实测】IPCU 字面量 17 次（基线里最多）；`CMailBoxTask`/`CCoreCommunicationDriver`；【推断】主核与协处理器握手失败会阻塞启动。 |
| L8 | DMA（`CDmaControlDriver`/`CXdmaControlDriver`） | 可能可打桩（1 块） | 若显示/存储走 DMA 就必须；纯 memcpy 语义可先打桩，但描述符格式一旦错会静默挂起。 |
| — | 显示链路（DPU/LVDS/状态 LCD） | **第一帧必须**（2–3 块） | 要"看到菜单"必然要 LVDS/DPU 出图；顶部状态 LCD 是**另一条**独立路径（`CStatusLcdSSIO` 走 SSIO），可以先不打。 |
| — | 按键面（开关矩阵 + 电子转盘） | 第一帧**不必**，但"按键操作"必须（1–2 块） | 无输入则菜单停在第 0 项，仍能出帧。 |

合计：L0–L7 = 9–11 块为"起来"的硬需求；再加显示 2–3 块 ＝ **11–14**；把 DMA/核间/音频/USB 全算 ＝ 18。

### 4.3 可以直接打桩（低风险）清单

GPIO 的写方向（只读回必须合理）、ADC（返回固定电压即可，`CAdConverterDriver`）、温度（`CThermistorAdService`）、GPS(`CGpsCommunicationDriver`)、热靴(`CHotshoeCommunication`)、遥控(`CRemoconService`)、USB(`CUdcDriver`)、音频(`CAudioService`)、镜头/AF/SR 的绝大部分（132 个类里，非"镜头已装"判定路径的都可先给常数）。
【未知】哪些 `CAf*/CSr*` 参与开机自检，本轮未验证。

---

## 5. 最难模拟的三个硬件块

**#1 DDR 控制器 + DDR-PHY（0x20050000 / 0x20060000）**
理由：① 这是唯一"配置错了整个系统立刻死"的块，而镜像本身就跑在它上面（装载基址 0x02000000 就是它管辖的地址空间）——模拟器必须先用软件内存"假装"这块 RAM 已经好了，再让固件去初始化同一块 RAM，语义上自相矛盾；② 【推断】DDR 初始化是"写参数→触发训练→轮询状态位"的状态机，训练结果（delay line 值）会被后续代码读回并参与判断；③ 没有文档就没有任何时序可依，只能靠"读回刚写入的值 + 恒定 ready 位"硬撑。风险等级：**会直接表现为死循环或数据校验失败**。

**#2 图像/显示流水线（`CMultipleImageProcess*` 12 个类 + DPU/LVDS）**
理由：① 【实测】12 个同前缀子块（1DLoader/Affine/Blend/CacheFlow/Csc/FreeRect/Gpc/Lut/Monitor/Spf/Store + 总控），说明是**多级流水线**而不是单个 framebuffer；② 每级之间大概率靠 DMA 描述符 + 完成中断串联，任何一级的完成中断没发，上一级就永久等待；③ 【实测】固件自己有 `LVDSTRG/LVDSCTL1/LVDSCTL2/LVDSCLKS/DATS00/DATS01` 的转储串，说明这些是"会被读回校验"的寄存器，不能只写不读。难点类型：**状态机 + DMA + 中断链**，三者叠加。

**#3 eMMC / flash 控制器（`CFlashMemoryDriver`/`CFlashDataManager`/`CFlashInternal`）**
理由：① eMMC 协议本身是命令/响应/CRC 状态机（【实测】字符串 `SendExtCSD_MMC Error!` 证明固件会发 CMD 读 ExtCSD 并检查错误），响应里的 CID/CSD/ExtCSD 必须自洽；② 传输是块+中断/DMA 混合，读时序错了表现为"校验和不匹配"而不是崩溃，极难定位；③ 【实测】还有并行的 `*Driver2` 第二套实现，说明有两条代码路径都要满足。难点类型：**协议状态机 + 时序 + 静默数据错误**。

（紧随其后的第 4 名：GIC 的链式中断控制器 —— 【实测】4 个 `*Chain*`/链式类。T-Kernel 的 SVC（【实测】字符串 `T-Kernel/OS SVC in execution`）与中断风暴耦合，pending/ack 语义错了会出现"偶发丢中断"，是最难 debug 的一类。）

---

## 6. 本轮没做完的（明确标注）

1. 【未完成】0x02000200 复位路径**完整的**前 N 条指令语义跟踪（只手工读到 0x02000320 附近，未跟到第一条外设写）。
2. 【未完成】0x02000450/0x02000458/0x02000464… 这批 boot 早期字面量的**具体数值**没有单独 dump（它们是 `LDR rX,[pc,#imm]` 的目标，值得下一轮直接看）。
3. 【未完成】77 个 MOVW/MOVT 物化地址的逐个上下文确认。
4. 【未完成】7 个 `BLOCK.REG` 转储名 → 地址的映射（需反汇编定位使用点；本机无 objdump/capstone，REA 也没有 Ghidra/Hopper provider ——【实测】`binary_session` 只暴露 `rea-artifact-graph` / `rea-dotnet-static` / `native-macos`(不可用)）。
5. 【未知】0xBA0000–0xD30000 那 1.66 MiB 规整数据表到底是什么（LUT/字形/测试图案皆未被证实）。
6. 【未知】clock/PLL 单元没有一个可识别的类名，其存在只是由 `CLKSTOP_*` 串推断。
