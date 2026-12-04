# GFX100S 模拟器最新版（86cb0997）对 K-3 II 项目的可借鉴点

> 参照对象：synced-86cb0997（2026-11-28T18:35Z，v0.3.1 之后 4 个提交）
> 本文只写**能落到宾得现有代码上**的东西。
> 证据标记：【实测】= 本次直接在对方源码/目录上核过；【提交】= 来自其 CHANGELOG/提交信息；【推断】= 由结构推导。

---

## 0. 一句话结论

GFX 那边真正值得抄的不是它的性能（Dynarmic JIT），而是它**把"不知道"变成了一等公民**，
以及它**用快照把实验成本压到了秒级**。这两件事正好对应宾得当前最大的两个痛点：
没有验收标准（= 未知没有被结构化）、每次探针都要冷启动（= 实验太贵所以只能少做）。

---

## 1. 双方量级对照（先明确差距在哪）

| 维度 | GFX100S（86cb0997） | K-3 II（本项目） |
|---|---|---|
| 语言 / 运行时 | Kotlin + C++ Dynarmic JIT | Python + Unicorn 2.1.4 |
| 源文件 | **1,708** | ~26 |
| 测试文件 | **481** | 18（60 个用例） |
| 设备定义 | **49 个 YAML**，JSON-Schema 校验 | 29 项，k3ii.json 内联 |
| 设备实现形态 | **49 个组件目录**（其中 40 个可独立发布 JAR），ServiceLoader 发现 | 9 个 Python 类 |
| 状态快照 | **每组件 Snapshot/Restore + 每组件 SnapshotTest** | 无 |
| 未知管理 | 每设备 unknowns + nextValidation；每寄存器 masks.unknown | 散文文档 |
| 假设管理 | **profiles**（同一设备多套可切换假设） | 改代码 |
| 跨机型 | catalog/bodies + soc 分离 | 单机型 |

差距是真实的，但**大部分差距不在"技术深度"，而在"结构化程度"**——后者可以低成本补上。

---

## 2. 应该借鉴的 8 件事（按对宾得的价值排序）

### ★★★ 2.1 快照：把实验成本从"分钟级"降到"秒级"

**对方做法**【实测】：

- component-api 有 StatefulComponent（saveSnapshot / restoreSnapshot）；
- **共 36 个 SnapshotTest**（Buttons / Battery / Cmos / Display / I2cBus / Lens / Mount / PowerPeer / Rtc / Sdcard / Shoulder / FlashImage / SocAdc …）；
- runtime 有顶层 EmulatorSnapshot v1 与 dump；
- 架构文档把"快照机制"列为运行时核心职责之一。

**宾得现状**【实测】：每次探针都从复位冷启动。

| 场景 | 当前成本 |
|---|---|
| 启动到 20M | **18.5 s**（本次实测） |
| 启动到 1.14e9（启动完成） | 约 100–150 s |
| 本轮 IRQ 扫描（58 个 × 冷启动） | **约 20 分钟**（02:39–03:00） |

**为什么这是第一优先级**：

> 我们之所以"取证多、建模少"，一半原因是**每个实验太贵**。
> 便宜的实验会改变行为方式，而不是改变态度。

**宾得可落地方案**（不需要换语言，也不违反零补丁）：

**方案 A（推荐）脏页快照**：

1. 挂 UC_HOOK_MEM_WRITE，只把**被写页**标记进 bitset（不记录每次写，开销小）；
2. 快照 = CPU context（context_save）+ 所有脏页字节 + 设备状态（Router 里 9 个有状态设备）+ ins 计数；
3. 恢复 = 重新映射内存 → 逐页写回 → 恢复 CPU context 与设备状态。

**可行性已量化**【实测】：20M 时整个 2 GiB DRAM 里**只有 157 个 64 KiB 块非零 = 9.8 MB**。
快照体积是 **~10 MB 量级**，写盘/读盘都在亚秒级。

**方案 B（兜底）写重放日志**：Router 的 log 已是 (pc, addr, value, size)，
但**只覆盖设备写，不覆盖 RAM 写**，需补一个 RAM 写日志。体积大得多，只在方案 A 走不通时用。

**预期收益**：58 个探针从约 20 分钟 → 约 1–2 分钟。阶段 1（EMTsk）实验次数会很多，这个杠杆最大。

---

### ★★★ 2.2 把"不知道"写成机器可校验的字段

**对方做法**【实测】：catalog/schema/device.schema.json 里 required 包含：

    schema  id  componentId  depends  version  name
    physicalIdentity  implementationStatus  implementationSources
    ports  unknowns  nextValidation

注意 **unknowns 和 nextValidation 是必填项**——一个设备如果没写"我还不知道什么"和
"下一步怎么验证"，**schema 校验就过不了**。

每个端口还要求 unknownCoverage；每个寄存器有：

    masks: { writable, preserve, unknown, prohibited }
    unknownBitPolicy
    sideEffects: { read, write, w1c, readClear, selfClear }
    timing
    status
    provenance: { address: {confidence, evidence}, width: {...} }
    evidence[]  tests[]  producerPcs[]  consumerPcs[]

而且**不认识的位就把整个掩码写成全 1**：

    masks: { writable: 0, preserve: 0, unknown: 4294967295, prohibited: 0 }
    unknownBitPolicy: "known-device-validation; never fallback"

**这正是宾得最缺的东西。** 我们的 k3ii.json 每项只有一个 evidence 字符串，
未知全在散文里，所以"下一步该验证什么"只能靠人记。**这也是"没有验收标准"的技术根因。**

**宾得落地**：给 k3ii.json 每项加三个字段（改动极小，收益极大）：

    字段 status          : "MODELED" / "PARTIAL" / "SHADOW_ONLY"
    字段 unknowns        : 字符串数组，写"我还不知道什么"
    字段 nextValidation  : 一句话，写"下一步怎么验证"

然后给 _analysis/verify_all.py 加一条检查：**每个设备都必须有非空 unknowns 与 nextValidation**。
这一步能让"下一步做什么"从人的记忆变成 CI 的一部分。

---

### ★★★ 2.3 profiles：把竞争假设变成可切换配置

**对方做法**【实测】catalog/devices/soc-panel.yaml 的 profiles 字段：

    profiles: [
      "disabled",
      "panel-init-once-v1",
      "panel-init-twice-v1",
      "panel-init-repeatable-v1",
      "panel-init-repeatable-a8000-experimental-v2"
    ]

同一个面板控制器，**保留了 5 套互斥假设**，可随时切换。寄存器描述里直接写：

    timing: "HYPOTHESIS: after one zero command, bit0 samples 0 then 1"

**为什么这对宾得特别重要**：显示和按键现在正是"假设空间很大"的地方。
我们目前是"改代码 → 跑 → 看结果 → 再改代码"，历史假设直接丢弃。
改成 profile 之后可以**一次运行扫描所有假设**，且不会丢失任何一个。

**宾得落地**：给 ShadowDevice 加 profile 概念（初始 2–3 个即可），
例如面板初始化 off / once / twice，再写个脚本枚举跑。

---

### ★★ 2.4 把 producerPcs / consumerPcs 挂在寄存器上

**对方做法**【实测】：每个寄存器都有 producerPcs（谁写它）与 consumerPcs（谁读它），
值是**具体固件地址**，例如 consumerPcs: ["0x01276988"]。

**宾得现状**：我们**已经有这个数据**——router.reads 是地址计数，router.log 带 pc——
但从来没回填到设备定义里，所以每次分析都要重跑一遍才知道谁读写了什么。

**宾得落地**：写一个脚本，把一次运行产生的 pc↔地址关系回填进 k3ii.json。
几乎零成本，且直接服务"谁在读按键块"这个问题。

---

### ★★ 2.5 HOST_CONTRACT_ONLY：把"逻辑契约"和"电气绑定"分成两件事

**对方做法**【实测】：catalog/devices/buttons.yaml 全文只有 18 行，核心是：

    physicalIdentity      : "UNKNOWN"
    implementationStatus  : "HOST_CONTRACT_ONLY"
    ports                 : []
    unknowns              : ["Physical device identity, reset values, wiring and full state machine are not qualified."]
    nextValidation        : "Trace selected original firmware consumers and retain refusal controls."

而 DisplayFactory.kt 暴露的是 **display.main / display.evf 两个 ARGB 帧缓冲端口**，
与真实面板时序**解耦**。

**这是对宾得最直接的一条方法论修正**：我们一直把"按键没工作"当成一个问题，
但它其实是两个：

1. **逻辑契约**：19 个键的按下状态（宿主侧完全可定义、可测试）；
2. **电气绑定**：这些状态怎么变成固件能读到的位（这才是未解决的）。

**宾得落地**：先定义 ButtonPort（键名 → bool），写测试证明宿主能按下/释放；
再单独攻电气绑定。好处是**"按键映射"这个目标立刻有了可交付的中间产物**，而不是一直悬在 0%。

---

### ★★ 2.6 按键的真实通路是"固件周期采样"，不是"投一个中断"

**对方做法**【实测】docs/architecture.md 的拓扑图里写着：

    buttons --> input["ADC / GPIO / power-peer 经 SPI1"]
    input -->|"固件采样 / ExtIRQ 167,168"| cpu

也就是：按键状态 → ADC/GPIO → **经 SPI1** → 固件**主动采样**；
只有快门 S1/S2 才有专门的外部中断（167/168）。

**对宾得的直接启发**：我们上一轮花了整整一轮在问"哪个中断是按键"，方向可能就错了。
键/GPIO 块 0x20A00000 **只写不读（78,850 : 0）**，最合理的解释不是"中断没接"，
而是**那个负责采样的东西从来没跑起来**——它大概率是一个周期任务，
和我们在找的那个"不存在的任务"是同一个。

**落地**：把"按键 = 某个中断"的假设**降级**，改成"按键 = 某个周期采样任务的读操作"，
并按这个方向去找读取方。

---

### ★ 2.7 用第三方固件当回归测试

**对方成果**【提交】：端到端跑通 **U-Boot 2024.10**（SD1 链式加载、LCDC1 vidconsole、
出现 gfx100s=> 提示符）与 **Alpine Linux**。

**为什么值得抄**：这是**与目标固件完全无关**的验收标准。
它证明的是"CPU/MMU/异常模型正确"，而不是"某个功能碰巧能跑"。

**宾得落地**：编一个几十行的 ARMv7 裸机测试（或直接跑一个已知 Linux 内核），验证：
异常返回、Data Abort 基址恢复、非特权访存、MMU 页表切换。
**这能把"引擎层"从"靠 K-3 II 固件间接验证"变成"本地可回归验证"**。

---

### ★ 2.8 组件化纪律（抄纪律，不抄工程）

**对方做法**【实测】：49 个组件目录（40 个可独立发布 JAR），通过 META-INF/services/ComponentFactory 发现；
每个组件：build.gradle.kts + config/*.yaml + src/main + src/test。

**不必抄 JAR**，但应该抄三条：

1. **一个设备 = 一个文件 + 一个窄接口 + 一个独立测试**（我们现在 9 个设备混在几个文件里）；
2. **设备配置外置**，代码里不写死基址（我们已经做了一半）；
3. **组件间依赖显式声明**（depends 字段），而不是靠 import 隐式耦合。

---

## 3. 可以直接照抄的技术清单（bug 级，逐条写测试即可）

对方在 86cb0997 这一轮补齐的 ARMv7 语义缺口【提交】：

| 项 | 说明 | 对宾得 |
|---|---|---|
| **CP14 ThumbEE** | 状态切换指令 | 低（T-Kernel 未必用），但值得测一次 |
| **LDRT / STRT** | ARMv7 非特权访存 | **高**——RTOS 用户任务切换时会用 |
| **Data Abort 基址寄存器恢复** | 异常返回后寄存器状态要正确 | **高**——我们反复出现"跑飞"，这类首当其冲 |
| **Prefetch Abort → 代码缓存失效** | 自修改代码 | 中（Unicorn 无 JIT 缓存，但需查 MMU 重映射） |
| **惰性 VFP 陷阱（FPEXC.EN==0）** | 只有真访问 FPU 才异常 | **中高**——固件初始化前碰 FPU 不陷阱就会掩盖真实 bug |
| **优雅关机刷 NVRAM** | 关机路径落盘 | 中——宾得有 C:\KB570*.BIN 等文件 |

**注意**：这些在 Unicorn 上**可能已经正确**，但"可能"不算数。
建议每条写一个最小测试，**结果写进设备/引擎的 unknowns / nextValidation**。

---

## 4. 不建议照搬的东西

| 项 | 理由 |
|---|---|
| **Dynarmic JIT + 864 行上游补丁** | 宾得当前约 12 MIPS，瓶颈在设备模型与工具链，不在解释器；换 JIT 是几周投入换不回来的东西 |
| **JavaFX 六面机壳 UI** | 超出本项目范围（明确不做整机身复刻） |
| **Kotlin / Gradle 工程体系** | 换语言重写是净损失；要抄的是结构不是工具链 |
| **Wi-Fi / USB-C 充电这类"宿主能力投射"** | 宾得目标不含联网与充电 |
| **40 个独立 JAR 的发布体系** | 单机型单仓库不需要 |

---

## 5. 一个反向提醒：对方也没解决这两个问题

**这一条很重要，避免我们误以为"抄了就能毕业"。**

【实测】GFX 的 buttons 与 display 两个设备，implementationStatus **都是 HOST_CONTRACT_ONLY**，
ports 都是**空数组**，unknowns 第一条都是：

> "Physical device identity, reset values, wiring and full state machine are not qualified."

也就是说：**"零补丁让固件把屏幕点亮、把按键识别出来"这件事，对方同样只做到"契约层"**。

他们比我们强的地方不是"已经解决了"，而是：

1. **把没解决的部分显式写成 unknowns**，所以不会自欺；
2. **把能解决的部分（帧缓冲契约、按键状态契约）先做出来**，所以有可交付的中间产物。

这两点恰恰是我们最该抄的。

---

## 6. 落地建议：插进宾得现有计划的前面

现有计划是「阶段 0 工具+标准 → 阶段 1 EMTsk → 阶段 2 显示 → 阶段 3 按键」。
建议在阶段 0 里插入三项（**都不碰固件，不违反零补丁**）：

| 新增 | 内容 | 工时 | 收益 |
|---|---|---|---|
| **0-A 快照** | k3ii/engine/snapshot.py：脏页 bitset + context_save + 设备状态 | 1 天 | 实验成本降一个数量级（18.5 s → ~1 s） |
| **0-B unknowns / nextValidation** | 扩 k3ii.json；verify_all.py 加"必填"检查 | 半天 | 把"没有验收标准"变成 CI 约束 |
| **0-C profiles** | ShadowDevice 支持 profile；面板先做 off / once / twice | 半天 | 假设不再丢失，可批量扫描 |

**做完 0-A 之后的直接效果**：阶段 1 里"试 N 种假设"从"要排期"变成"随手跑"。
这会实实在在地改变推进方式，而不只是文档更漂亮。

### 6.1 与现有阶段 0 的合并

| 原阶段 0 任务 | 状态 |
|---|---|
| 0-1 让注入式观察对 IRQ 29 可用 | 保留（已定位为 WFI 观察问题） |
| 0-2 屏幕的完成条件 | 保留，可**直接采用 2.5 的帧缓冲契约形式** |
| 0-3 按键的完成条件 | 保留，可**直接用 2.5 的 ButtonPort 契约形式** |
| 0-4 H-IDLE 证伪实验 | 保留 |
| **0-A 快照** | **新增，优先级最高** |
| **0-B unknowns** | **新增** |
| **0-C profiles** | **新增** |

建议顺序：**0-A → 0-B → 0-C → 0-1 → 0-2/0-3 → 0-4**。
理由：0-A 让后面每一项都变便宜；0-B/0-C 是纯结构改动、无风险；
0-1 依赖观察手段，放其后。

---

## 7. 一句话总结

**GFX 值得抄的是三件事：快照（让实验变便宜）、unknowns / nextValidation（让"不知道"变成 CI 约束）、
profiles（让假设可以并存）。**

**它同样没解决"零补丁点亮屏幕和按键"**——但它把没解决的部分诚实地说出来了，
并且先把契约层做出来。这一点比任何技术细节更值得学。

---

## 附录：本文核对过的对方文件

| 路径 | 用途 |
|---|---|
| docs/architecture.md | 模块划分、组件拓扑、按键与显示通路 |
| catalog/schema/device.schema.json | 设备必填字段（含 unknowns / nextValidation） |
| catalog/devices/buttons.yaml | HOST_CONTRACT_ONLY 的最小样例（18 行） |
| catalog/devices/display.yaml | 显示契约与 unknowns |
| catalog/devices/soc-panel.yaml | profiles 机制与 per-register 元数据 |
| catalog/devices/soc-adc.yaml | masks.unknown 全 1 写法 |
| catalog/devices/soc-keyed-io.yaml | 848 行，per-register producerPcs / consumerPcs |
| components/buttons/.../ButtonsFactory.kt | 19 键位掩码、事件发布、快照 |
| components/*/src/test/.../*SnapshotTest.kt | 全树共 36 个快照测试 |

**核对方式**：直接读取 synced-86cb0997 源码树，非引用二手总结。

