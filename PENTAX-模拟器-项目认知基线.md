# PENTAX 相机固件模拟器 —— 项目认知基线（v1）

> **这份文档是什么**：从对 `gfx100s-emulator` 的完整剖析 + 对 PENTAX K-3 II / 645Z 官方固件的一手逆向中，沉淀出来的**新项目事实基线**。
> **怎么用**：新对话开始时把它整份喂给模型（或让它先 `read` 这个文件），作为"我们不重复研究、直接进入设计"的前提。
> **证据分级**（全文严格遵守）：
> - **【实测】** = 我在本机亲手跑出来的结果，可复现
> - **【社区】** = 来自公开逆向仓库/文档，我**未独立复核**
> - **【推断】** = 由实测+常识推出，未经证实
> - **【未知】** = 目前没有任何可靠信息
>
> 最后更新：2026-11-27

---

## 0. 一句话定位

> **在 PC 上跑宾得相机原厂固件**：用 ARMv7-A 解释器执行 K-3 II（或 645Z）的未修改固件镜像，用软件重建它周围的 SoC 外设与机身，让原厂菜单、对焦算法、成像链路真正跑起来。

它不是"宾得风格 UI 模拟器"，也不是"改固件刷真机工具"。它和 `gfx100s-emulator` 是同一条路线：**零固件补丁，把缺失的硬件行为补在模拟器里**。

---

## 1. 为什么选宾得（选型逻辑）

在评估过佳能 / 尼康 / 索尼 / 松下 / 奥林巴斯 / 哈苏 / 徕卡 / 适马 / 宾得之后，宾得成为**除富士外最可行的第二条路线**，理由是可以量化的：

| 维度 | 宾得 K-3 II | 对比 |
|---|---|---|
| 固件可公开下载 | ✅ 官网，免登录 | 哈苏要解密、徕卡要 FR 核、Phase One 拿不到 |
| 容器可解 | ✅ **纯 XOR，无压缩、无签名**（已解） | 松下 ECDSA P-256、尼康签名墙 |
| ISA 有现成模拟器 | ✅ ARMv7-A Cortex-A9 | 徕卡 M240 是富士通 FR 核，全世界没有现成 ISA 模拟器 |
| 社区先例 | ⚠️ **无整机仿真**，但有真机刷写闭环 + Unicorn 函数级 harness | 富士有 fujihack/fujimod/fffw 三个成熟项目 |
| SoC 资料 | ❌ 无 datasheet，但**有社区逆出的 MMIO 表** | 645Z 连这张表都没有 |

**关键判断：宾得至今没有任何一台机身的整机固件仿真**（已核实：GitHub 搜 `qemu-frn` = 0 结果；搜 `pentax emulator` 只有 PS5 模拟器、K200D 的 USB 协议模拟、一个电影机滤镜 App）。
→ 这既是风险（没有前人铺路），也是价值（**你就是第一个**）。

**K-3 II 优于 645Z**：同容器、同 CPU、同 RTOS，但镜像只有一半（16 MiB vs 32 MiB）、有社区逆出的 MMIO 表、有真机验证过的刷写闭环。**除非目标明确是"中画幅"，否则选 K-3 II。**

---

## 2. 已确证的平台事实

### 2.1 型号与固件包

| 项 | K-3 II（首选目标） | 645Z（备选中画幅目标） |
|---|---|---|
| 固件文件 | `fwdc230b.bin` | `fwdc224b.bin` |
| 大小 | **16,838,656 B（0x100F000）** | **33,615,872 B（0x200F000）** |
| SHA-256 | `a33485f3…4c901a9a` | `3ae2a833…370ad41d64` |
| 版本 / 日期 | **v1.12 / 2021-07-20** | **v1.30 / 2017-06-29** |
| 官方包 | `k3ll_v112.zip`（14,498,772 B） | `645Zv130.zip`（22,655,632 B） |
| 下载页 | `ricoh-imaging.co.jp/japan/support/download/digital/k3_2.html`（日文页仍在，英文页已撤） | `…/digital/645z_s.html` |
| 升级方式 | SD 根目录 + 开机按 MENU | 同 |

全部【实测】。固件**仅在机主许可下使用**，不得再分发。

### 2.2 容器格式（这是本项目最省事的一环）

```
0x0000000 – 0x0000100   XOR 区 A  →  ARM 异常向量表
0x0000100 – 0x0000200   明文主头（IV 就在 0x100）
0x0000200 – 主镜像尾     XOR 区 B  →  主镜像（K-3 II 16 MiB / 645Z 32 MiB）
副镜像基址 – +0x80      明文副头（IV = "OIOSMUON"）
+0x80 – 文件尾          XOR 区 C  →  副镜像 61,312 B（8 位 MCU）
```

**主头字段（【实测】逐字节核对）**

| 偏移 | K-3 II | 645Z | 含义 |
|---|---|---|---|
| 0x100 | `"HOKKTKIYHTNTMU "` | 同 | **常量 IV**（不是每文件随机） |
| 0x124 | `Copyright (C) RICOH IMAGING COMPANY, LTD.` | 同 | |
| 0x14E | `PENTAX K-3 II` | `PENTAX 645Z` | 型号串 |
| 0x15A | `Version 1.12      ` | `Version 1.30      ` | 版本串 |
| 0x110 | `0x23A`(570) | `0x223`(547) | **model id** |
| 0x114 | `0x1309C` | `0x13010` | script id |
| 0x1F0 | `0x9BA2E395` | `0x21BB2C23` | **校验补偿字**（改包后重算这里） |
| 0x1F8 | `3A 02 3A 02 A5 5A 5A A5` | `23 02 23 02 A5 5A 5A A5` | model 标记 ×2 + 魔数 |
| 副头基址 | `0x1000000` | `0x2000000` | |
| 副头型号 | `PENTAX K-3MC` | `PENTAX 645D II` | 内部代号 |

**解密算法（【实测】，与公开实现 `inspect_firmware.py` 逐行一致）**

32 位小端、0x80 字节一块：
```
a = iv0 + ~iv2 ;  b = iv1 + ~iv3 ;  terms = (a, b, ~a, ~b)
key[8j+i]   = terms[i] + iv[j] - 1      (j = 0..3, i = 0..3)
key[8j+4+i] = terms[i] - iv[j] - 1
每块：  word[k] ^= (key[k] - block_offset)
```
参考实现：`twang2218/pentax-firmware-tool`（GPL-2.0）→ `yunhyok/pentax-k3ii-firmware-analysis` 的 `inspect_firmware.py`。

**解密效果【实测】**：熵 K-3 II `7.93 → 5.76`，645Z `7.84 → 3.63`。**说明镜像是未压缩的代码，可直接反汇编。**

### 2.3 校验律（【实测】复算通过）

| 校验 | 结果 |
|---|---|
| 主镜像 `[0, 主镜像尾)` 全部 32 位**小端**字和 | **= 0** |
| 副镜像区 `[副头基址, 文件尾)` 全部 32 位**大端**字和 | **= 0** |
| 魔数/model 标记 | `0x1F8` 与主镜像末尾处各一份 |
| 签名 / 公钥 / 证书 | **无**（全镜像无 RSA/AES/PKI 结构） |

→ 改包的代价只是"补 `0x1F0` 那个补偿字"。【社区】`evilpunisher78/pentax-k3ii-mod` 已在**真机**上验证这条链路（刷到 1.66，带 1.67 回滚镜像）。

### 2.4 运行时（【实测】字符串直接给出答案）

| 事实 | 证据（解码镜像里的字符串/字节） |
|---|---|
| **CPU = ARMv7-A Cortex-A9 级** | `0x20C: ee100f10`（`MRC p15,0,r0,c0,c0,0` 读 MIDR）+ `0x448: 0xFFF0` 掩码 + `0x44C: 0xC090` 比较值（Cortex-A9 part 0xC09） |
| **镜像基址 0x02000000，复位入口 0x02000200** | 首 8 字 `e59ff018 ×5, e320f000, ea000009, e59ff018`（标准 ARM 向量表）；`0x20 = 0x02000200` |
| **RTOS = T-Kernel** | `T-Kernel`、`T-Kernel/OS SVC in execution`、`SWI #6 (T-Kernel/OS & Extended SVC)`、`SWI #9 (T-Kernel/DS)`、`TKernelStkSz`、`Task : %03d/%03d`、`Semaphore`、`8CMailbox` |
| **有独立图像 DSP（代号 SAMBA-Z）** | `UPDATING DSP FIRMWARE`、`DSP VER:%d.%02d.%02d.%02d`、`DSP CHIP VER`、`[ComSvcs] BOOT UPLOAD ERROR`、`[ComSvcs] BOOT VERIFY ERROR`、`[ComSvcs] SAMBA-Z BOOT NG`、`CPU TO DSP COM ERR`、`C:\KB%03ldDSP.BIN` |
| **存储 = eMMC** | `SendExtCSD_MMC Error!` |
| **传感器读出 = 1D-Loader DMA** | `CMultipleImageProcess1DLoaderDriver` + `1DLOADER.LD_CTL / LD_STRAT[2] / LD_END[2] / LD_PHSZ / LD_PVSZ / PREFETCH_1D` |
| **K-3 II 有内置 GPS** | `CGpsDataManager`、`CGpsCommunication`、`CGpsDriverFactory`、`[CPU-GPS(7E)] TIMEOUT ERROR`（645Z 无） |
| **无内置 Wi-Fi** | 只有 `FLUCARD_for_PENTAX` 与 `PENTAX_*` SSID 模板（SD 卡式 Wi-Fi） |

### 2.5 标定数据体系（决定"要不要真机"的关键）

【实测】镜像里有一整套工厂标定服务：

`CAdjustMemoryService`、`CAdjustMemoryInfoBase`、`CAfAdjustData`、`CAfFactory`、`CRootFactory`、`CLrom2DistortionCor`/`CLrom3DistortionCor`、`CAfsensorFpnInfo`/`CAfsensorMemFpnInfo`/`CAfsensorMonitorFpnInfo`/`CAfsensorPdWhiteDefectsInfo`/`CAfsensorMemWhiteDefectsInfo`、`CAfDefectCorrection`、`STOREVFPNDATA`、`DO_DA_CALIB`、`Adjust Data Err! Pixel Correct Data Around All Dead. X %d Y %d`

并且支持**把标定数据以文件读写**：`CPU_ADJ_DAT_READ/WRITE`、`DSP_ADJ_DAT_READ/WRITE`、`ALL_ADJ_DAT_READ`、`C:\KB%03ld.ADJ`。

> **这条决定了项目的现实路径**：更新包是**每台都一样的通用镜像**，标定是**产线逐台写入**的，物理上不在包里。但固件能从 SD 卡读写 `.ADJ` → **只需借用一台真机一次，导出 `.ADJ` + 拷一份卡内容**，不需要拆机/JTAG/NOR dump。

### 2.6 外设地址（部分已核实）

【实测】以下地址在解码镜像里**以字面量形式出现**（我逐个扫过）：

| 地址 | 命中次数（K-3 II） | 含义【社区】 |
|---|---|---|
| `0xD0002000` | 21 | GPIO |
| `0x20050000` | 5 | DDR 控制器 |
| `0x20060000` | 7 | DDR 控制器（PHY/第二组） |
| `0xC0000000` | 5 | SRAM（信箱在 `+0x1FF8/0x1FFC` = `A55A5AA5`） |
| `0xFFF6F000` | 2 | EXIU（外部中断单元） |
| `0x30080000` | 7 | USIO（串行） |

【社区】补充（**我未复核**）：`IPCU 0xFFF50000`、`SD 0xC6000000 / 0xC7000000`、`USB 0xC3000000`。来源：`evilpunisher78/pentax-k3ii-mod` 的 `notes/hw_soc.md`。

### 2.7 核的数量（【社区】+【推断】）

| 核 | 作用 | 证据强度 |
|---|---|---|
| ARM Cortex-A9 | 主 CPU，跑 T-Kernel | 【实测】 |
| ARMv5（C-Core） | 第二核，同镜像内 `0x02020100` 起 | 【社区】 |
| F²MC-8L 兼容 8 位 MCU | `PENTAX K-3MC`，61,312 B 副镜像 | 【实测】副头 + 尺寸；【社区】判为 F²MC-8L |
| H8S/2000（SRIC / SAMBA-Z） | 防抖/图像处理控制 | 【推断】来自 `SAMBA-Z` 串 |

---

## 3. 与 GFX100S 路线对照（决定"哪些能抄、哪些别抄"）

### 可以整套照搬的方法论（这才是真正值钱的）

1. **Discovery 循环**：`启动 → 记录未知 MMIO 访问 → 用最小有限行为建模 → 再启动`。
   GFX100S 项目把它产品化成 `DiscoveryJournal`（16,384 条，记录 `seq/addr/tick/pc/lr/value/width/core/region/reason`）+ `DiscoveryStrategy`（51 个具名策略，含 `once/twice/repeatable` 这种"这个寄存器能不能被读第二次"的粒度）。
2. **三档执行模式**：`strict`（未知访问一律拒绝，用于回归）/ `discovery`（只允许显式有限假设，且**不计为成功启动**）/ `relaxed`（未知外设自愈，面向用户）。
3. **证据分级标签**：`DAT`（固件二进制里定位）/ `SOURCE`（反汇编证实）/ `TEST` / `SIM` / `HYPOTHESIS`。GFX100S 的地址字典里 `HYPOTHESIS` 出现 3,246 次 vs `DAT` 1,404 次——**大约一半是推断**，这个比例必须公开。
4. **组件化 + 窄 ABI**：一个外设一个 JAR，只依赖 `component-api`，运行期发现。
5. **地址字典即数据**：YAML 描述 SoC/机身/寄存器，编译成文档与运行时表，禁止手改生成物。
6. **宿主/客户机分界原则**：光学（玻璃、散景、滤镜）在宿主；成像链路（ISP 命令、编码、写卡）在固件。**绝不把固件算过的东西在宿主重算一遍。**

### 可以直接复用（近似平台无关）

- **动态加载的 ARM 执行器**：Unicorn（GFX100S 项目早年用 Unicorn，后来为性能换成自研 Dynarmic 绑定；我们起步用 Unicorn 就好）。
- **DMA/MMIO 路由、快照/续跑、性能剖析、日志体系**的骨架。
- **宿主侧的光学/成像/UX 层**（镜头模型、滤镜栈、3D 场景、主题、快捷键映射），与机身无关的部分可直接搬。

### 不能复用（必须重写）

- **所有 SoC 外设模型**：SPX4（富士）与 Milbeaut 系（宾得）完全不同。
- **固件容器解析**：富士是 XOR-0xFF + FFLZ 压缩；宾得是定长 XOR、无压缩。
- **镜头协议**：富士是 LENSCOM/SPI；宾得是 KAF2/KAF4 卡口 + SDM 马达，完全不同。
- **catalog 数据**：22 万行，全是 GFX100S 的。

---

## 4. 方法论基线（新项目从第一天就要立的规矩）

1. **文件即镜像**：宾得的更新包解开就是**一张平坦 ARM 镜像**（base `0x02000000`、entry `0x02000200`），不像富士要过压缩段。这是巨大的优势——**第一版就可以"映射 16 MiB + 从 0x02000200 起跑"**，等价于 GFX100S 的 Flash-Direct。
2. **先打桩，后求真**：DSP、副核（8 位 MCU）、eMMC 一开始全部用"永远成功"的桩，先把主 CPU 跑起来。
3. **每个桩都要显式留痕**：日志里必须区分"固件真的这么做了"和"我们替它做了"。GFX100S 用 `[FALLBACK][…]` / `HYPOTHESIS` 标记，我们沿用。
4. **不许猜外设语义**：拿不到行为就记录成未知访问，不要发明。
5. **一切数字可复现**：每个结论要么有脚本、要么有日志、要么有行号。

---

## 5. 阶段路线与工作量

以 GFX100S 项目（约 6 人年）为标尺：

| 阶段 | 目标 | 估算 | 状态 |
|---|---|---|---|
| **T0 取证** | 拿到固件、解包、反汇编、抽出驱动清单与 MMIO | **已完成**（本项目已产出） | ✅ |
| **T1 起跑** | Unicorn 从 `0x02000200` 跑起来，未知访问全部记录，不崩 | 2–4 周 | 待做 |
| **T2 内核** | 跑过 T-Kernel 初始化：时钟/DRAM/GIC/定时器/串口 | 2–4 人月 | |
| **T3 出画面** | LCDC 初始化 + 显示驱动 + 首帧 | 再 3–6 人月 | |
| **T4 能拍照** | 传感器 1D-Loader + DSP 上传校验 + JPEG + SD 写卡 | 再 6–12 人月 | **最大不确定性** |
| **T5 可用** | 菜单全链路 / 回放 / 双卡 / 转盘 / 电源 / 多语言 | 再 12–24 人月 | |

**做到"证明方法可行"（T1–T3）约 6–12 人月；走完全程 2–4 人年。**

---

## 6. 需要在设计对话里拍板的 8 个问题

1. **目标机身**：K-3 II（推荐，代价最低）还是 645Z（中画幅，但难一档）？
2. **是否接受"真机数据"依赖**：先做到 T3 再决定？还是现在就找机主要 `.ADJ`？
3. **DSP 策略**：整体打桩直到 T4，还是尽早逆 `BOOT UPLOAD/VERIFY` 协议？
4. **执行器**：Unicorn（快起步）还是自研/绑 Dynarmic（GFX100S 的最终选择）？
5. **是否做副核**（8 位 MCU）：先桩掉，还是同步建模？
6. **UI 形态**：抄 GFX100S 的"六面机身 + 配置中心"，还是先纯窗口（LCD + 按键面板）？
7. **外设推进顺序**：按"启动必需"（时钟/DRAM/GIC/定时器/UART）还是按"看得见效果"（LCDC/传感器）？
8. **代码起点**：从 GFX100S 仓库 fork 改（省 scaffold，但要剥离 SPX4 的一切），还是新建仓库只借方法论？

---

## 7. 风险与未知

| 风险 | 级别 | 缓解 |
|---|---|---|
| **DSP（SAMBA-Z）是黑盒**，ISP 在它里面 | 🔴 最高 | 先出"裸 Bayer"，相机 JPEG 之后再说；或从 DSP 协议字符串反推 |
| **无 SoC datasheet / teardown** | 🔴 高 | 静态分析抽 MMIO + 社区 `hw_soc.md` + 试错 |
| 四颗异构核 | 🟠 中 | 除 A9 外全部打桩到 T4 之后 |
| 无真机 = 无法验证保真度 | 🟠 中 | 明确定位为"lab 级"，或借一次真机拿 `.ADJ` |
| 社区极小（两个 0-star 仓库、2026-11 才出现） | 🟠 中 | 直接联系 `evilpunisher78`（有真机、在刷改版固件） |
| **法务**：固件 EULA 通常禁止 reverse-engineer | 🟡 需评估 | 不分发固件、不提供刷机工具、只做研究 |

**明确的未知（不要在文档里编）**：SoC 具体型号、中断控制器/UART/DMA/eMMC 控制器基址、BootROM 行为、DRAM 容量与时序、SAFOX 11 的寄存器协议、DSP 的命令通道语义。

---

## 8. 现成资源

### 本地产物（本次会话已生成）

| 路径 | 说明 |
|---|---|
| `_research/k3ii_fw/fwdc230b.bin` | K-3 II 官方 v1.12 原件（16,838,656 B） |
| `_research/k3ii_decoded.bin` | **K-3 II 解码后的 16 MiB ARM 镜像**（Ghidra 可直接加载，base 0x02000000） |
| `_research/px_fw/fwdc224b.bin` | 645Z 官方 v1.30 原件（33,615,872 B） |
| `_research/p645z_decoded.bin` | 645Z 解码后的 32 MiB 镜像 |
| `_research/p645z_notes.md` | 645Z 取证笔记（容器/校验/解码结果） |
| `_research/k3ii1..3.cjs`、`k3boot.cjs`、`k3adj.cjs` | K-3 II 容器解析 / 解密 / 寄存器标签 / 启动自足性 / 标定字符串统计脚本 |
| `_research/verify645.cjs`、`pxchk.cjs` | 645Z 解密复核 + 校验律复核 |
| `_research/k3ii_inspect.py` | 参考解码器（GPL-2.0，用于交叉验证算法） |

### 外部参考

- 容器/重打包：<https://github.com/yunhyok/pentax-k3ii-firmware-analysis>
- 真机刷写闭环：<https://github.com/evilpunisher78/pentax-k3ii-mod>
- 更早世代的容器分析：<https://github.com/yunhyok/pentax-q7-firmware-analysis>（Q7 = MIPS32 + ThreadX）
- 跨代容器分析：<https://github.com/yunhyok/pentax-k3iii-firmware-analysis>（K-3 III = Socionext SC2000A / Milbeaut M10V，4×Cortex-A7 + Linux 子系统）
- K10D 反编译：<https://github.com/Penth4x/k10d-firmware-c>（Fujitsu FR，非仿真器）
- 方法论参照（富士）：<https://github.com/moeKiwiSAMA/gfx100s-emulator>、<https://github.com/justjake/fujimod>、<https://github.com/tiredboffin/fffw>

---

## 9. 术语

| 术语 | 含义 |
|---|---|
| **fwdc###b.bin** | 宾得固件更新包内的镜像文件，编号随型号/版本变 |
| **Nucleus / T-Kernel** | 宾得用的 TRON 系 RTOS（K-3 II/645Z 实测为 T-Kernel；早期机型有 μITRON/pSOS 适配） |
| **SAMBA-Z / SRIC** | 图像处理/防抖控制子系统的内部代号（H8S/2000 系） |
| **K-3MC / 645D II** | 分别是 K-3 II / 645Z 的**内部代号**（写在副镜像头里） |
| **`.ADJ`** | 工厂标定数据文件（`C:\KB%03ld.ADJ`），可从固件菜单导出到 SD 卡 |
| **1D-Loader** | 传感器逐行读出 DMA 引擎 |
| **Flash-Direct** | 不执行 BootROM、直接从镜像入口起跑的启动方式（GFX100S 的默认路径） |

---

## 10. 一句话总结

> **这条路是通的**：固件能合法拿到、容器当场就能解开、镜像是未压缩的 ARM 代码、CPU 是烂大街的 Cortex-A9、连外设地址都已经露出了一角。
> **真正的墙只有一堵**：SoC 的寄存器语义与那颗 DSP 里的 ISP。
> **这意味着项目的正确姿势是"先证明能开机，再决定要不要为它买一台二手 K-3 II"。**
