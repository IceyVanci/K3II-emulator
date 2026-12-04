# T1 — 系统定时器基址定位（K-3 II 固件 `_research/k3ii_decoded.bin`）

镜像：平坦 ARM，基址 0x02000000，大小 16,838,656 B（4,209,664 words）。全部地址为 VA。
只记录实测；未验证的推断均标「推断」。

---

## 0. 结论先行（供 20 行摘要用）

| 候选 | 真实 [base+off] 访问（实测） | 是否像 tick 计数器 |
|---|---|---|
| 0xFFEE0000 | **0 处**（21 个引用点全部是把常量当返回值/分支值，加载后下一句即 `ldmia sp!,{...,pc}` 或 `b`） | 否 |
| 0xFFD60000 | **2 处**，偏移全为 +0x28（0x021382C4、0x02138350），且是 `ldreq` 条件路径 | 否 |
| 0xFFF60000 | **3 处**，偏移全为 +0x28（0x024CAC1C、0x02546664、getter 0x022F4F48） | 否 |

**判断：三者都不是系统 tick 定时器。** 在本镜像中，"计数器 +0x00 高频读 / +0x04 比较值 / +0x08 使能"这个形态在 0xE0000000–0xFFFFFFFF 全域**没有实测到**。系统 tick 定时器基址仍为【未知】。

---

## 1. 三个基址的 xref --offsets 原始结果（工具原样输出）

`node _analysis/xref.mjs _research/k3ii_decoded.bin <基址> --offsets`

### 0xFFEE0000 — 21 个出现点 / 21 个 LDR 引用，汇总
```
R32:0x00000004 x26   R32:0x00000000 x21   W32:0x00000004 x13
R32:0x00000024 x2    R32:0x00000008 x2    R32:0x00000018 x1
R32:0x00000020 x1    R32:0x00000010 x1    R8:0x0000001c  x1
合计 9 个不同偏移
```
**这个形态就是任务描述的"计数器"形态（+0x00 读、+0x04 读写）——但它是假的，见第 2 节。**

### 0xFFD60000 — 21 / 21
```
R32:0x00000004 x2    R32:0x00000028 x2    R8:0x0000003b x1
合计 3 个不同偏移
```

### 0xFFF60000 — 10 / 10
```
R32:0x00000004 x5   R32:0x00000028 x5   R32:0x00000000 x4   W32:0x00000028 x4
W32:0x00000008 x3   R32:0x00000030 x3   R32:0x00000108 x3   W32:0x00000000 x2
W32:0x00000004 x2   W32:0x0000000c x2   R32:0x0000000c x2   W32:0x00000030 x2
W32:0x00000108 x2   W32:0x00000010 x1   W32:0x00000014 x1   W32:0x00000018 x1
W8:0x00000014 x1    W8:0x00000035 x1    W8:0x00000036 x1
合计 19 个不同偏移
```

---

## 2. 逐点复核：为什么 0xFFEE0000 的"计数器形态"是伪迹

工具 `xref.mjs` 的 `offsets()` 是「从引用点往后 60 条指令、只要 `Rn==reg` 就记一次」。它**不判断控制流**，而这三个基址的引用点几乎全部落在函数末尾（加载常量作返回值），于是 60 条窗口直接跨过 `ldmia sp!,{...,pc}` 进入下一个函数，把下一个函数的寄存器用法算了进来 → 缺陷 (b) 的典型放大。

自写脚本 `_analysis/t1_ctx.mjs`（加载点前后打印，遇 `ldmia sp!,...pc` / `bx lr` / `b` 即停）逐点输出：

### 0xFFEE0000：21/21 个引用点在加载后 1–2 条指令内终止
| 加载指令 | 目标寄存器 | 紧接的下一条 | 该窗口内是否有 [reg,#imm] |
|---|---|---|---|
| 0x02128C88 | r0 | `ldmia sp!,{r4,r5,r6,pc}` | 无 |
| 0x02129860 | r0 | `ldmia sp!,{r4,r5,r6,pc}` | 无 |
| 0x0212A5E4 | r0 | `ldmia sp!,{r4,r5,r6,pc}` | 无 |
| 0x0212B3C0 | r6 | `b 0x0212B430` | 无 |
| 0x0212CA00 | r0 | `ldmia sp!,{r4,r5,r6,pc}` | 无 |
| 0x0212D768 | r0 | `ldmia sp!,{r4,r5,r6,r7,r8,r9,r10,pc}` | 无 |
| 0x0212E7D0 | r0 | 同上 | 无 |
| 0x0212FB5C | r0 | `ldmia sp!,{r4..r8,pc}` | 无 |
| 0x02131160 | r0 | `ldmia sp!,{r4..r8,pc}` | 无 |
| 0x0213230C | r0 | `ldmia sp!,{r4,r5,r6,pc}` | 无 |
| 0x02133904 | r5 | `mov r4,r0` / `b lt` | 无 |
| 0x02134048 | r0 | `ldmia sp!,{r4,r5,r6,pc}` | 无 |
| 0x02135648 | r0 | `add sp,#0xC` / `ldmia sp!,...pc` | 无 |
| 0x02136AB4 | r2 | `cmp r1,#1` / `b lt` | 无 |
| 0x0213828C | r0 | `ldmia sp!,{r4,r5,r6,pc}` | 无 |
| 0x0213D5B0 | r0 | `ldmia sp!,{r4..r8,pc}` | 无 |
| 0x0213E110 | r0 | `ldmia sp!,{r4..r8,pc}` | 无 |
| 0x02140014 | r6 | `b 0x021400B0` | 无 |
| 0x02144398 | r5 | `b 0x021443A4` | 无 |
| 0x02145C84 | r7 | `cmp r0,#1` / `b lt` | 无 |
| 0x02615A78 | r4 | `b 0x02615B04` | 无 |

统计：15 点紧接返回（`ldmia sp!,{...,pc}`），5 点紧接无条件 `b`，3 点紧接条件分支；**0 点在窗口内解引用该寄存器**。
⇒ **0xFFEE0000 在整个镜像中实测 0 处 [base+off] 内存访问**，工具报告的 `R32:0x00 ×21 / R32:0x04 ×26 / W32:0x04 ×13` 全部来自缺陷 (b)。

### 0xFFD60000：21 点中 17 点是 `ldreq` 条件选值
典型（0x02128CB0）：
```
0x02128CB0  ldreq r5,[pc,#0x77C]   ; lit 0x02129434 = 0xFFD60000
0x02128CB4  beq   0x02128CF0
```
0xFFEE0000 与 0xFFD60000 在池中相邻（0x02129430 / 0x02129434），二者都是"少见路径的返回值常量"。
真实解引用只有 2 处，且都落在 +0x28：
```
0x021382C4  ldreq r4,[pc,#0x7B4]   ; lit = 0xFFD60000
0x021382C8  ldrne r4,[r4,0x028]
```

### 0xFFF60000：10 点，真实解引用 3 处，偏移全部是 +0x28
```
0x022F4F48  ldr r0,[pc,#0x078]  ; 0xFFF60000
0x022F4F4C  bx  lr                        ← getter

0x02546664  ldr r0,[pc,#0x014]  ; 0xFFF60000
0x02546668  cmp r1,#0
0x0254666C  ldr r1,[r0,#0x028]
0x02546670  orrne r1,r1,#4
0x02546674  biceq r1,r1,#4
0x02546678  str r1,[r0,#0x028]
0x0254667C  bx  lr                        ← 对 +0x28 的第 2 位做 set/clear

0x024CAC1C  ldr r0,[pc,#0xC6C]  ; 0xFFF60000
0x024CAC20  eor r2,r1,#1
0x024CAC24  ldr r1,[r0,#0x028]
0x024CAC28  strb r1,[r0,+r2,lsl ...]
0x024CAC2C  str r1,[r0,#0x028]
0x024CAC30  bx  lr
```
**没有实测到任何 +0x00 的读、+0x04 的比较值写、+0x08 的使能位。** 工具报告中 0xFFF60000 的 `W32:0x00/0x04/0x08 ×2..3`、`R32:0x108/0x30` 等，来自 0x022F4F48 这个只含 `ldr+bx lr` 的 getter 之后 60 条窗口内的下一个函数（缺陷 b）。

---

## 3. 独立普查（绕开三个缺陷的重写扫描）

脚本 `_analysis/t1_scan.mjs` / `_analysis/t1_periph.mjs`：
- 修正 (a)：除字面量池外，另扫 `movw+movt` 组合（movt 前 3 条内同寄存器 movw）；
- 修正 (b)：沿线性流前进，遇到**该基址寄存器被写**立即停止（不再累加），遇到控制流终止（`bx`/`b`/`ldm...pc`/`ldr pc`）也停止；
- 未修正 (c)：Thumb-2 的 `LDR literal (0x48xx)` 不在覆盖内——仅影响 VA 0x022E0000 附近的 Thumb 块，本文所有结论都不依赖该区域。

结果（全镜像，任意基址）：**1633** 个基址至少有 1 次"同基本块内 [base+off]"访问。
限定 0xE0000000–0xFFFFFFFF：**24** 个。按访问点数排序全部列出：

| 基址 | 有效引用点 | 实测偏移形态 |
|---|---|---|
| 0xFFFFA040 | 4 | R+0x000 ×4, W+0x000 ×3 |
| 0xFFF64000 | 4 | W+0x000 ×4, W+0x020 ×4 |
| 0xFFFB0000 | 4 | W+0x000 ×3, W+0x008 ×2, R+0x008 ×1, W+0x00C ×1 |
| 0xF8100600 | 4 | R+0x008 ×4, W+0x008 ×4, W+0x004 ×2, R+0x004 ×2 |
| 0xF8100000 | 3 | R+0x000/R+0x004/R+0x008 各 1，同址各写 1，W+0x040/W+0x044 各 1 |
| 0xFFF60000 | 3 | R+0x028 ×3, W+0x028 ×2 |
| 0xFFF64020 | 2 | W+0x000 ×2 |
| 0xFFFB000C | 2 | W+0x000 ×2 |
| 0xFFFB0008 | 2 | W+0x000 ×3 |
| 0xFFF50000 | 2 | R+0x900 ×2 |
| 0xF8101000 | 2 | R+0x180/R+0x000 各 1，同址各写 1 |
| 0xFFD60000 | 2 | R+0x028 ×2 |
| 0xF8102770 / 0xF81027B0 / 0xF81027F0 | 各 2 | R+0x000 ×4, W+0x000 ×2 |
| 0xF810010C, 0xF8100110, 0xFFFB0010, 0xF8000000, 0xF810000C, 0xF8100010, 0xF8102000, 0xF8102730 | 各 1 | 单偏移读或写 |
| 0xE61B1060 | 1 | W+0xFFFF75 ×1（疑似误码/数据） |

**没有任何一个基址同时出现「+0x00 高频读 + +0x04 写 + +0x08 位操作」。** 最接近 +0x00/+0x04/+0x08 三连的是 0xF8100000（各 1 读 1 写）与 0xF8100600（+0x04/+0x08 读改写），但访问点只有 3–4 个，且是"写 110(0x6E) 到 +0x04、再读改 +0x08 的位段"这种配置型序列（0x022E6938 起），不符合 tick 轮询。

另外注意：0xFFEE0000 在上表中**完全缺席**，这与第 2 节的"0 处解引用"互相印证。

---

## 4. tick 循环（读计数器 → 比较 → 条件跳转）

**无（实测为 0 个）。** 没有一个"同一基址先读 +0x00 再 cmp 并回跳"的真循环。

扫描过程与两次自证伪（都记下来，因为很容易被误读）：

`_analysis/t1_loops.mjs`（枚举全部后向 `B/BL`，在 [目标,分支] 内找"高地址字面量装载 + 同基址访问"）首版在 6,000 万级内层迭代上 OOM（4 GB 堆，18–19 s），加 4000 条上限后仍超 120 s 预算，**未产出数据**。

`_analysis/t1_loops2.mjs`（限制回跳 ≤ 0x100 字节）跑通，得 73 个候选，其中 55 个读 +0x000/+0x004。**逐条手工复核后全部为伪命中**，原因是我自己的两个 bug：

1. **循环起点少算 PC+8**：`target = insn + 8 + off`，我写成 `insn + off`，所有报告的 loop 起点比真实分支目标早 2 条指令，于是把分支**前面**的 `ldr rX,=常量` 和 `ldmia sp!,{...,pc}` 一起圈进了"循环体"。
2. **未建模 BL 的调用破坏（call-clobber）**：跨过 `bl` 之后仍把 r0 当作"基址寄存器"，于是把"函数返回值的 +0x04"算成了"基址 +0x04"。

三个典型伪命中（实测反汇编）：

```
0x02137024  cmp r4,r0
0x02137028  ble 0x0213703C
0x0213702C  ldr r0,[r15,#0x20C]  ; 0x02137240 = 0xFFEE0000
0x02137030  ldmia sp!,{r4..r8,pc}        ← 立刻返回；分支目标是 0x02137034 而不是 0x0213702C

0x0214154C  ldr r0,[r15,#0x304]  ; 0xFFF60000
0x02141550  ldmia sp!,{r4..r10,pc}       ← 同样立刻返回
0x02141564  mov r9,r0 / bl 0x022ECFB8
0x0214156C  ldr r4,[r0,#0x004]           ← r0 是 callee 返回值，不是 0xFFF60000

0x0214023C  ldr r0,[r15,#0x8C8]  ; 0xFFF60000
0x02140240  add sp,#0xC / ldmia sp!,{...,pc}
```

**结论：tick 轮询循环未测到——「无」。** 不能推断"不存在"：真循环可能用 `add rB,rBase,#imm` 形式、或在 Thumb 区（缺陷 c）。
附带纠正第 2 节的一个口径：**同一个字面量池条目可被多条 `ldr` 共用**（0x02137240 被 0x0213702C、0x02137D58、0x02138038、0x0213E748 至少 4 处共用），`t1_ctx.mjs` 只映射到最近的 1 条，所以"21 个引用点"是字面量条目数、不是 `ldr` 条数；但对上述 4 处新点手工复核后，**它们同样都是 `ldr 常量; 立即 ldmia sp!,{...,pc}`**，0xFFEE0000 仍无任何一处被解引用。

---

## 5. 四个 timer 驱动类名（typeinfo / vtable / 构造点）

字符串实测位置（ASCII，全镜像唯一/2 处）：

| 类名字符串 | VA | 出现次数 |
|---|---|---|
| `C32bitReloadTimerDriver` | 0x020D1E3D | 1 |
| `CCoreReloadTimerDriver` | 0x020D1D75 | 1 |
| `CGPTimerDriver` | 0x020D13F0 / 0x020D1C82 | 2 |
| `CPwmTimerInterruptDriver` | 0x020D2082 | 1 |

**从 typeinfo 表出发定位 vtable：无。**
- 在整镜像中搜索指向这些字符串地址的 4 字节指针（Itanium RTTI `type_info` 的 `__name` 字段、或 vtable 前的 typeinfo 指针都会产生这种指针）：**0 处**（4 个名字、5 个地址，全部 0 引用）。
- 说明这些名字不是 RTTI 名字，而是某张名字表里的条目。实测上下文（0x020D1C40 起，把非可打印字节显示为 `|`）：
```
...ufactureRamData|21CAfOperationAlgorithm|21CFlashInternalFactory|21CGPTimerDriverFactory|
21CHotshoeCommunication|21CLvInformationService|21CSoftSIODriverFactory|21CSwitchServiceFactory|
21CTestAfFocusWidthInfo|21CTestAfPwmControlInfo|22CAfSensorCommunication|22CBvdInformationService|
22CCameraInformationBase|22CCoreReloadTimerDriver|22CCpuDataServiceFactory|22CDisplayServiceFactory|
22CElectronicCompassInfo|22CElectronicDialService|22CExtFlashDriverFactory|22CRemoconServiceFactory|
22CTestAfTemperatureInfo|23C32bitReloadTimerDriver|23CAfColorTemperatureInfo|23CAfExposureInfo|
```
形态：NUL 分隔、每项以 2 个十六进制字符开头（"21"/"22"/"23"）+ 类名，表内混有 `...Factory` 名字。**该前缀的含义未验证，不作语义断言。**
⇒ 构造点/vtable 定位：**无**（本次未取得）。

---

## 6. 判断与验证方法

**判断：0xFFEE0000、0xFFD60000、0xFFF60000 都不是系统 tick 定时器。三者都不是"计数器"，其中前两个根本没有被当指针解引用。**
置信度：**高（0.9）**——依据是逐点复核的 21/21 与 3/3 全覆盖，以及全域普查里 0xE0000000–0xFFFFFFFF 只有 24 个基址、无一具备计数器形态。

真正基址的候选面（实测，未下结论）：
1. 0xF8100000 区块（含 0xF8100600 / 0xF8101000 / 0xF8102770…）：是全域内唯一出现"+0x00/+0x04/+0x08 同址访问"的外设簇，且 0x022E6820–0x022E694C 有连续的配置序列。
2. 0xFFF64000（W+0x00、W+0x20）、0xFFFB0000（W+0x00/+0x08/+0x0C）：均为纯"配置写"，无读回，更像复位/门控寄存器。
3. 0x308FF100 一带已被 R4 证伪（`add{cond} pc,pc,r0,lsl#2` 编码），本报告未复检。

建议的验证顺序（每条都能独立出结论）：
1. **修好 loop 扫描**（当前是唯一硬缺口，且**必须**先修两个 bug）：`target` 要按 `insn+8+off` 算（`t1_loops2.mjs` 少加了 8）；遇 `bl` 要把 `r0-r3/r12/lr` 的基址候选作废（call-clobber）。修好后重跑即可给出真循环地址；现有 73 个候选**不可直接引用**。
2. **看中断向量表的定时器入口**：在 0x02000200 起的向量表/异常处理里找调用 `C32bitReloadTimerDriver`/`CCoreReloadTimerDriver` 名字表项被引用的服务注册流程（名字表项本身无 RTTI 指针，需从名字表结构体反查）。
3. **动态验证**（最省时）：模拟器里对候选基址的每次 MMIO 读返回递增计数，看是否触发固件既有轮询超时/让 tick 前进；先把 0xF8100000 区块与 0xFFF60000+0x28 做单点写日志，确认哪些地址被真正轮询。
4. **交叉固件比对**：`_research/p645z_decoded.bin` 里同样三个常量是否出现（若 0xFFEE0000/0xFFD60000 在 645Z 也大量作返回值出现，则进一步坐实它们是软件常量而非 MMIO）。

---

## 7. 工具缺陷影响（必读）

| 缺陷 | 对本次结论的影响 |
|---|---|
| (a) 只认字面量池，不认 MOVW/MOVT | 已用 `t1_scan.mjs` 补扫 movw+movt；三个候选本来就以池字面量出现，**不影响**本报告对三者的判定。补扫也未新增 0xFxxxxxxx 候选基址（24 个基址中无 movwt 来源）。 |
| (b) 不跟踪基址寄存器重载 | **决定性**。0xFFEE0000 的"计数器形态"100% 由此产生（21 点全部在函数尾，60 条窗口跨过返回进入下一函数）。0xFFF60000 的 `W32:0x00/0x04/0x08`、`R32:0x108` 同样如此。**凡是用 xref --offsets 得出的偏移直方图，都必须先按"加载点后是否立刻返回"过滤。** |
| (c) 不识别 Thumb `LDR literal (0x48xx)` | 本报告未覆盖 VA 0x022E0000 附近 Thumb 块内的字面量引用；该区域实测有 `0xF8100600`(0x022E6938) 等 ARM 侧访问，Thumb 侧是否还有别的定时器基址**未测**。 |

---

## 8. 复现命令

```bash
node _analysis/xref.mjs    _research/k3ii_decoded.bin 0xFFEE0000 --offsets
node _analysis/xref.mjs    _research/k3ii_decoded.bin 0xFFD60000 --offsets
node _analysis/xref.mjs    _research/k3ii_decoded.bin 0xFFF60000 --offsets
node _analysis/t1_ctx.mjs  _research/k3ii_decoded.bin 0xFFEE0000 --post 12   # 逐点上下文（停在返回/分支）
node _analysis/t1_scan.mjs _research/k3ii_decoded.bin                          # 全基址普查（修正 a/b）
node _analysis/t1_periph.mjs _research/k3ii_decoded.bin --min 0xE0000000 --max 0xFFFFFFFF
node _analysis/t1_names.mjs _research/k3ii_decoded.bin                          # 类名/指针引用
```
