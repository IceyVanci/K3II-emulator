# S1 — 参考项目（GFX100S 模拟器）工程量基准

> 目的：把参考项目"建模一个 SoC 外设"折算成可复用的工程量系数，供 PENTAX 项目做评估换算。
> 口径声明：本文所有数字都标注 **[实测]**（我跑的脚本输出）/ **[推断]**（由实测数据推出）/ **[未知]**（没测到）。
> 参考项目根目录：`F:\gfx100s-emulator\gfx100s-emulator-main`

## 0. 可复现命令

```powershell
cd F:\gfx100s-emulator\pentax
node _analysis/s1_gfx_census.mjs "F:\gfx100s-emulator\gfx100s-emulator-main"
# 完整输出已存档: _analysis/s1_gfx_census.out.txt
```

行数口径：数 `\n` 的个数；文件末尾无换行则 +1（**不是** `wc -l` / PowerShell `Measure-Object -Line` 的"末行不计"口径，后者会少算 0.2%~2%）。脚本对 catalog 与源码用同一口径，故内部自洽。

---

## 0.1 先纠正任务描述里的一个路径

任务说"address-catalog/catalog/ 下的 YAML"。实际位置是 **仓库根的 `catalog/`**，不在 `address-catalog/` 下。

- `catalog/devices/*.yaml` = 49 个设备的寄存器字典（**内容是 JSON，只是扩展名叫 .yaml**）——这才是"寄存器/字段定义条目"的来源。[实测]
- `components/*/config/*.yaml` = 每个组件 1 行 profile 指针（例：`profile: gicv2-catalog-experimental-v1`），**不含**寄存器定义，故不存在重复计数。[实测]
- `address-catalog/` 模块（6,123 行）= **编译/校验器**，不是字典本身。[实测]
- 其它 catalog 文件不是寄存器字典：`catalog.yaml`（62 行索引，devices 49 条）、`inventory.yaml`（50 条清单元数据）、`bodies/gfx100s/body.yaml`（212 个 MMIO 窗口 + 18 mirrorSet + 13 profileWindow，**窗口级**不是寄存器级）、`soc/xp4/address-space.yaml`（14 diagnosticProfile）、`firmware/gfx100s/2.13/firmware.yaml`（28 memoryProfile / 4 section / 78 evidence）。[实测]

---

## 1. 表：组件 -> 定义条目数 -> 实现行数 -> 行/条目

### 1.1 总量（[实测]）

| 指标 | 数值 |
|---|---|
| catalog/devices YAML 文件数 | 49 |
| MMIO port 数 | 157 |
| **寄存器定义条目（register entries）** | **1,516** |
| **字段定义条目（field entries）** | **1,580** |
| 字段中的 enum 值 | 20 |
| 条目按 count/stride 展开后的寻址字数 | 46,637（其中 soc-isp 一个组件占 41,781，是缓冲/LUT 型大窗，不是 4 万条手写寄存器） |
| components 模块数 | 49 |
| .kt 文件数 | 402 |
| **实现行（src/main）** | **96,314** |
| 测试行（src/test） | 61,310 |
| 合计 | 157,624（任务给的 158,338 与之相差 0.45%，属计数口径差异） |
| 测试占比 | 38.9% |

### 1.2 逐组件 CSV（[实测]，单位=行）

表头：`component, implStatus, regEntries, fieldEntries, main, test, total, linesPerRegEntry`

```
battery,HOST_CONTRACT_ONLY,0,0,60,112,172,-
bcm43438,PARTIAL,0,0,3223,342,3565,-
buttons,HOST_CONTRACT_ONLY,0,0,135,228,363,-
cmos,PARTIAL,0,0,9310,3939,13249,-
display,HOST_CONTRACT_ONLY,0,0,115,262,377,-
flash-image,HOST_CONTRACT_ONLY,0,0,1698,1364,3062,-
i2c-bus,HOST_CONTRACT_ONLY,0,0,2033,1000,3033,-
lens,HOST_CONTRACT_ONLY,0,0,13285,7196,20481,-
max17048,PARTIAL,0,0,484,113,597,-
mma8452q,PARTIAL,0,0,599,149,748,-
mount,HOST_CONTRACT_ONLY,0,0,1402,1270,2672,-
optical-filter,PARTIAL,0,0,2999,1181,4180,-
power-peer,HOST_CONTRACT_ONLY,0,0,933,1248,2181,-
rear-touch-ic,PARTIAL,0,0,805,190,995,-
rtc,SOURCE_PROTOCOL_MODEL,0,0,886,896,1782,-
sdcard-reader,HOST_CONTRACT_ONLY,0,0,4448,2003,6451,-
shoulder-display,HOST_CONTRACT_ONLY,0,0,347,500,847,-
shutter,PARTIAL,0,0,692,171,863,-
soc-adc,PARTIAL,18,18,688,390,1078,38.2
soc-configuration,PARTIAL,23,23,1464,524,1988,63.7
soc-dma,PARTIAL,17,17,2423,2354,4777,142.5
soc-dram,PARTIAL,949,949,2003,1619,3622,2.1
soc-flash,PARTIAL,33,33,1008,1008,2016,30.5
soc-gic,PARTIAL,18,18,1392,682,2074,77.3
soc-gpio,PARTIAL,9,9,938,988,1926,104.2
soc-hdmi,PARTIAL,15,16,482,308,790,32.1
soc-i2c,PARTIAL,8,8,463,404,867,57.9
soc-isp-cmd,PARTIAL,27,27,2102,1055,3157,77.9
soc-isp-setup,PARTIAL,7,7,1413,703,2116,201.9
soc-isp,PARTIAL,120,120,14205,8167,22372,118.4
soc-jpeg,PARTIAL,41,41,2625,1895,4520,64.0
soc-keyed-io,PARTIAL,7,7,163,138,301,23.3
soc-method4,PARTIAL,13,13,545,398,943,41.9
soc-panel,PARTIAL,9,9,650,356,1006,72.2
soc-sd-host,PARTIAL,61,120,3213,3320,6533,52.7
soc-sdio,PARTIAL,1,1,694,186,880,694.0
soc-selection,PARTIAL,3,3,261,164,425,87.0
soc-serial-engine,PARTIAL,4,4,969,725,1694,242.3
soc-spi,PARTIAL,8,8,2123,1914,4037,265.4
soc-system-control,PARTIAL,56,58,1388,1011,2399,24.8
soc-temperature,PARTIAL,15,15,265,283,548,17.7
soc-timer,PARTIAL,3,3,776,389,1165,258.7
soc-uart,PARTIAL,18,18,884,524,1408,49.1
soc-vglib-init,PARTIAL,33,35,8217,8740,16957,249.0
spi-input,HOST_CONTRACT_ONLY,0,0,69,275,344,-
system-memory,HOST_CONTRACT_ONLY,0,0,243,275,518,-
temperature-sensor,HOST_CONTRACT_ONLY,0,0,66,120,186,-
tmd2772,PARTIAL,0,0,554,118,672,-
wm8962,PARTIAL,0,0,574,113,687,-
```

### 1.3 这条 CSV 怎么读（[推断]，重要）

1. **"行/条目"不是常数，差两个数量级**（2.1 ~ 694）。原因：register entries 是**字典行**，不是"寄存器个数"。soc-dram 的 949 条里 686 条是 PHY 窗口的**机械枚举**（2.1 行/条），soc-timer 的 3 条覆盖 8 通道（258.7 行/条）。
2. **49 个组件里 23 个（47%）一条寄存器定义都没有**，却写了 **44,960 行实现**（device 家族）。即参考项目近一半的组件根本不走 MMIO 字典——它们是 I2C/SPI 协议模型、光学模型、SD 卡镜像模型。[实测]
3. 统计上较稳的系数（[实测] median）：MMIO 组件 **16 条定义 / 989 行实现 / 68.1 行每定义条**。

---

## 2. 五个"启动必需"模块细读

| 模块 | 定义条目 | 展开后寻址字数 | main 行 | test 行 | 合计 | 行/条目 | 行/字 |
|---|---|---|---|---|---|---|---|
| soc-gic | 18（12 distributor + 6 interface） | 393 | 1,392 | 682 | 2,074 | 77.3 | 3.5 |
| soc-timer | 3 | 17 | 776 | 389 | 1,165 | 258.7 | 45.6 |
| soc-uart | 18（4 个 port） | 20 | 884 | 524 | 1,408 | 49.1 | 44.2 |
| soc-dram | 949（10 个 port） | 1,936 | 2,003 | 1,619 | 3,622 | 2.1 | 1.0 |
| soc-gpio | 9（2 个 port） | 129 | 938 | 988 | 1,926 | 104.2 | 7.3 |
| **合计** | **997** | **2,495** | **5,993** | **4,202** | **10,195** | — | — |

以上全部 [实测]（_analysis/s1_gfx_census.out.txt SECTION 3）。

### 2.1 soc-gic —— 中断控制器

- 规模：`GicFactory.kt` 1,094 行 + `GicSnapshotCodec.kt` 298 行。[实测]
- 中断源：代码断言 `require(irq in 32..511)`（GicFactory.kt:616），行数组按 512 长度分配（`toList()=List(512)`，:111/:162；`private val cap = 512`，:177）；每核本地 32 线。cluster profile 固定 4 核（`override val coreCount=4`，:878）。**故可寻址共享中断线 = 480 条（32..511）**。[实测=代码断言；物理真值未知]
- 状态机（一句话）：多核 GICv2 的 **pending → active → inactive 生命周期**，带每核 32 深 active stack（`MAX_NATIVE_STACK = 32`，:47）；EOI 必须精确匹配栈顶否则抛异常（:707 处 `require(write && stackSize > 0 && value == stackData[stackSize-1])`）。
- 另维护一份 **2,464 B（0x9A0）的 C-ABI 影子结构**（`GicV2ShadowLayout`，:9-51），供 Dynarmic JIT 走原生快速路径——即"寄存器模型"之外的第二份状态。

### 2.2 soc-timer —— 8 通道倒计数器

- 规模：`TimerFactory.kt` 518 行 + `TimerSnapshotCodec.kt` 258 行。字典只给 3 条（o0 / counter count=8 stride=8 / reload count=8 stride=8）。[实测]
- 通道/中断源：**8 个通道（0..7）**，每通道可路由 1 条 IRQ，取值域断言 32..511（`integer(raw["irq"],32..511)`，:297）；`routes=IntArray(8)`。[实测]
- 状态机：每通道 (stored, reload, enabled, deadline) 的**绝对 tick 到期**模型（`Counter.value(now)` 用 deadline 算术而非每 tick 递减）；到期时先 preflight 全部到期通道再统一提交并发边沿中断（`beforeInstruction`，:307-350）；另有 **256 槽事件环**（`EventRing.cap = 256`，:43）记录每次过期的调度/观测 tick。语义约定：Ch6=显示/背光定时器，Ch7=OS 节拍。[实测=代码常量；物理真值未知]

### 2.3 soc-uart —— PL011（3 通道）

- 规模：`UartFactory.kt` 884 行单文件，字典 18 条 / 4 port。`MULTI_CHANNEL_COUNT = 3`、`MULTI_CHANNEL_WORD_COUNT = 12`、窗口 0x4C 字节（0x00..0x48），每通道 12 个字（dr/fr/ibrd/fbrd/lcr-h/cr/ifls/imsc/ris/mis/icr/dmacr）。[实测]
- 中断：PL011 的 RX/TX/RT 三位（`PL011_INT_RX=0x10` / `PL011_INT_TX=0x20` / `PL011_INT_RT=0x40`）；命名了 1 条 GIC 线 `UART1_GIC_IRQ = 258`。[实测]
- 状态机：**每通道 RX FIFO（ArrayDeque）+ 全局 TX 环 65,536 B（`TX_RING_CAPACITY`）** 的收发状态，加上时钟门控（`initiallyClocked` / `unclockedAccessPolicy=allow-warn|abort`）——即"未开时钟就访问"是可观测的拒绝路径。[实测]

### 2.4 soc-dram —— 冷启动 4 阶段 FSM（字典条目最多）

- 规模：主实现 7 个文件共 2,003 行（DramFactory 430 / DramColdStartController 422 / DramCommandBank 311 / DramPairBank 306 / DramSnapshotBank 220 / DramHardwareGeometry 179 / DramPhyReplay 135）。[实测]
- 寄存器：字典 949 条 = 1,936 字。类注释自述布局（**作者声明，我未独立核对物理真值**）：preinit 24×4B、commit 1 字、ctl0 31 个精确偏移、phy0 **686** 个精确偏移（洞 0x035C..0x1FFF 拒绝）、arbiter **392** 个、bridge 8 个、stage1 flag 1 个（DramColdStartController.kt:11-17）。[实测=字符串存在；地址真值未知]
- 状态机（一句话）：`initStage 0..4` 的 **4 阶段初始化 FSM** + `commitPending/ctl0AckPending` 两个握手位（:26-30，`isInitComplete = initStage>=4 && !ctl0AckPending`），未列出偏移/非对齐/非 32 位一律 fail-closed（:19）。
- 无中断、无 DMA 端口：它是纯"内存 bring-up + 回放"模型，却仍 2,003 行——说明**"字典大"不等于"逻辑多"**。

### 2.5 soc-gpio —— 16 bank + 机械快门 FSM

- 规模：`GpioFactory.kt` 938 行；字典 9 条 = 129 字（16 bank × 8 个寄存器，stride 64；+1 个全局字 0xFFF41500）。[实测]
- 中断源：**9 个具名 IRQ 常量**（154/156/161/162/167/168/170/172/177），注释给出映射规则 `EXTINT #N -> GPIO(0,N) rising=151+N / falling=167+N`（:15-25）。[实测=代码常量]
- 状态机（一句话）：**焦平面快门机械模型**——两组马达（GPIO(1,0) PWM / GPIO(7,7..8) H 桥）驱动帘幕，按 `CAM_TRAVEL_TICKS=100_000` / `CAM_CONTINUE_TICKS=4_000_000` / `CURTAIN_EDGE_TICKS=80_000` / `CURTAIN_PULSE_EDGES=6` 产生光断续器边沿（:31-34），状态（curtainEdgesRemaining 0..6、curtainDeadline、curtainPulses）还要进快照（:797-861）；另有前拨盘 4 相 Gray 正交（`FRONT_DIAL_CW_CYCLE=[0,2,3,1]`，每挡 ≥`4_050_000` ticks 防抖动混叠）。[实测=代码常量]

> 这 5 个模块**单独不足以启动**。它们依赖 substrate：`component-api` 8,050 + `runtime` 41,723 + `cpu-dynarmic` 5,766 = **55,539 行 Kotlin**，外加 `tools/native` **40,556 行 C/C++/H**（.c 16,706 / .cpp 16,900 / .h 9,346 / .hpp 946）。[实测]

---

## 3. 三个换算系数

### 3.0 分层口径（[实测]）

用代码里是否出现 `TickAwareMmioDevice` / `InterruptSource|setLine` / `DmaPort` 三个能力标志做客观分层：

| 层 | 定义 | n | 中位定义条目 | 中位 main 行 | 中位 行/条目 | 均值 main 行 |
|---|---|---|---|---|---|---|
| A 简单（无 tick/irq/dma） | 纯寄存器读写 | 5 | **7** | **482** | **32.1** | 741 |
| B 有状态（任一 tick/irq/dma） | 定时/中断/DMA | 21 | **18** | **1,008** | **72.2** | 2,269 |
| 全部 MMIO | — | 26 | 16 | 989 | 68.1 | 1,975 |
| 条目 >= 40 的大件 | — | 5 | 61 | 2,625 | 52.7 | 4,687 |

A 层成员：soc-hdmi(15 条/482 行)、soc-isp-setup(7/1,413)、soc-keyed-io(7/163)、soc-selection(3/261)、soc-system-control(56/1,388)。

### (a) 每个"简单外设模型"（无状态机，纯寄存器读写）

- **典型行数 482 行实现（中位），区间 163 ~ 1,413。**
- **典型寄存器数 7 条定义（中位），区间 3 ~ 56。**
- **典型密度 32 行/定义条目。**
- 若加同等比例单测约 ×1.6（参考项目全局测试占比 38.9%）。[推断]
- 注意下界极小：`soc-keyed-io` 7 条定义只用 163 行 → "纯读写寄存器阵列"确实能做到 20+ 行/条。

### (b) 每个"有状态外设模型"（DMA / timer / GIC 这类）

- **典型行数 1,008 行实现（中位），区间 265 ~ 14,205。**
- **典型寄存器数 18 条定义（中位），区间 1 ~ 949。**
- **典型密度 72 行/定义条目**（≈ 简单外设的 2.2 倍）。
- 单看真正"有硬时序"的几件套：**timer 776 / uart 884 / gpio 938 / gic 1,392 / dma 2,423 行**。[实测]
- **每加一个"必须精确复现的时序约束"，成本跳一档**：timer 用绝对 deadline + 批量 preflight + 256 槽事件环；GIC 加 32 深 active stack + 2,464 B 影子 ABI；gpio 加机械快门 + Gray 正交 + 快照恢复。

### (c) 参考项目把哪个子系统做得最厚（前 5）+ 原因

按我测到的行数排序（[实测]）：

| # | 子系统 | 行数 | 占比 | 为什么这么厚（读代码/文档判断）|
|---|---|---|---|---|
| 1 | desktop（JavaFX 六面机壳 + 三屏 + CLI/控制台 + i18n + 4 层 E2E） | **90,305** | 全仓 ~25% | 作者选择"复刻实体相机操作台"而非只做 headless：六面机身、悬浮 EVF、模式拨盘 P/S/A/M/C1..C6、4 套机身主题、5 套 UI 主题、6 国语言（README.zh-CN.md:61）。**这块对"能不能跑固件"不是必需的。** |
| 2 | runtime | **41,723** | ~12% | owner 线程 + 4,096 页表直达 MMIO 路由 + 快照 v1 + 配置/HTTP 控制（architecture.md:110-124）。**模拟器骨架，不可省。** |
| 3 | tools/native（C/C++/H） | **40,556** | ~11% | Dynarmic FFM 桥（62 项 C ABI 导出）+ SIMD 渲染/ISP + Vulkan 光学 + 编解码（architecture.md:121）。为 **MIPS 数字**买单：40.32→46.09→53.93→67.63 MIPS。 |
| 4 | 组件三巨头：soc-isp 22,372 / lens 20,481 / soc-vglib-init 16,957 | **59,810** | ~17% | ISP 是固件真正画东西的通道（41 port / 120 条，含 41,781 展开字）；lens **0 条寄存器定义**却是第二大组件（纯光学仿真：10 套镜头 + 散景 + 19 种胶片 LUT）——**产品功能，非仿真必需**；vglib 是 OpenVG 软件光栅器（固件用它画 UI）。 |
| 5 | 其余设备建模：组件内 97,909 + cpu-dynarmic 5,766 + firmware 5,664 + address-catalog 6,123 + component-api 8,050 | — | — | 真正的"设备建模"只剩 26 个 MMIO 组件 = 51,354 行。 |

**结论句（[推断]）**：本项目 **不是**把预算花在 MMIO 寄存器上（1,516 条字典 + 51,354 行 ≈ 全仓 14%），而是花在 (i) 像素通路（ISP/VGLIB/lens/cmos ≈ 6 万行）、(ii) 宿主 UI（9 万行）、(iii) 原生 JIT 桥（4 万行）。对"能不能启动"真正关键的是 runtime + component-api + 5 个启动外设 ≈ **6.1 万行**。

---

## 4. 作者原话（6 条，含文件与行号）

> 1. **docs/architecture.md:22** —— 「**组件存在、宿主设置可改、模型支持与固件真实访问是四种不同状态。**」
>    （作者把"实现了"与"固件真的用到"严格分开，这是它敢标 HOST_CONTRACT_ONLY 的原因。）

> 2. **docs/architecture.md:85** —— 「**单源维护**：`catalog/` 按"架构地址空间 → SoC 布局 → 机身/固件 → 区域实例 → 设备实例 → 寄存器 → 字段"分层维护。修改后执行 `:address-catalog:compileCatalog` 生成 `catalog/compiled/` 与 `docs/generated/`，`stageRuntime` 装配同一编译字典，**禁止手改生成物**。」

> 3. **docs/architecture.md:87 与 :104** —— 小节标题「**严格预检与拒绝不降级**」；正文「**跨寄存器、跨区或跨洞访问先做全段检查再原子提交，不产生部分写、部分样本消费或越界 DMA；静态查询不触发设备读或推进时钟。**」

> 4. **docs/architecture.md:79** —— 「`:components:soc-timer` 建模 `0xFFF3C300` `bits[23:16]` 按通道写掩码与 Ch6（显示/背光定时器）/Ch7（OS 节拍 `SPI 64`）观测，**防止误写 `0x00FF0000` 关断屏幕背光**；`:components:soc-uart` 支持零售 UART0 时钟门控与 64 KiB TX 环。」
>    （这条最能说明难点：不是读不懂寄存器，而是**一个 bit 写错就黑屏**。）

> 5. **docs/architecture.md:117** —— 「**LDRD/STRD 实机对齐强制（`fuji_check_ldrd_strd_align`）**：在慢路径与原生 Fast-Step v2 同步强制 ARMv7 Table A3-1 对齐规则（`va & 3 != 0`、或 `va & 7 != 0` 且 `SCTLR.A == 1` 或落在 Non-Cacheable/Device/Strongly-Ordered 页时触发 `DFSR = 0x001/0x801` 对齐异常）……」

> 6. **README.zh-CN.md:25 与 :27** —— 「模拟器中的 SoC 外设、中断时序及光学/ISP 模型**仅为在 PC 上启动并体验相机操作系统而近似实现——它们可能且确实会与真实的 GFX100S 硬件存在差异**。」/「请**勿**将本代码库视作权威硬件规格书。」

补充两条对评估特别有用的（README.zh-CN.md:60 / :131）：固件是「**0 固件二进制补丁**」跑起来的；「默认情况下，模拟器**仅需**官方 `GXUP0004.DAT` 即可通过 **Flash-Direct** 模式正常启动——**真机转储完全不是必需项**」。

---

## 5. 给 PENTAX 的换算（[推断]）

```
生产行数 ≈ 55,500（substrate: runtime + component-api + cpu 桥）
        + 500  × N_简单外设        （区间 160~1,400）
        + 1000 × N_有状态外设      （区间 780~2,400）
        + 2600 × N_大件(>=40 条)   （区间 1,400~14,200）
        × 1.6（若含同等比例单测）
```

对照本仓：全部 26 个 MMIO 组件 = **51,354 行**，即 **1,516 条字典 / 33.9 行每条的全局均值**（被 dram 的 949 条机械枚举拉低；**用中位数 68 更稳**）。

三条可直接引用的判断：
1. **"寄存器字典条目"不能当工作量单位** —— 同一参考库里 2.1 ~ 694 行/条，差 300 倍。估算必须按"有无状态机 / 有无绝对时序"分层。
2. **启动成本的大头不是外设** —— 5 个启动必需外设只要 5,993 行，但 substrate 要 5.5 万行。
3. **"菜单+按键"目标里按键本身极薄** —— `buttons` 组件 135 行、`soc-gpio` 938 行；真正厚的是宿主 UI（desktop 90,305 行）。PENTAX 若用 HTTP/控制台驱动按键，可砍掉这一大块。

---

## 6. 缺口与未知（明确列出）

- 【未完成】**desktop / runtime 子包的逐包行数**：子包遍历脚本连续失败（exit 1、无 stdout），我只有模块级合计（desktop 90,305 / runtime 41,723）。"前 5 厚子系统"里 desktop 与 runtime 的**内部构成**因此是【推断】不是【实测】。
- 【未完成】没读 `lenses/`、`configurations/`、`skills/` 的内容，只测了行数（lenses 998 / configurations 0）。
- 【未知】catalog 里所有 offset/base 地址（如 0xFFF3C300、0xFFF41500）都只是**作者在字典/注释里的声明**，我**没有**用固件或真机做任何交叉验证。本文出现的任何地址，语义一律为"这个十六进制串出现在某文件某行"。
- 【未知】作者声明的寄存器名（ISENABLER、PL011_DR 等）是否与真芯片一致——作者自己在 README.zh-CN.md:25-27 说不保证。
- 【未知】没有任何编译/运行验证（本机无 JDK 25 + Dynarmic 原生库），所有行数/条目数都是**静态文本统计**，不代表可编译或可运行。
- 【未知】任务给定模块行数（components 158,338 等）与我的口径相差 0.1%~0.5%，未追查差异来源（最可能是行尾/末行计法）。
