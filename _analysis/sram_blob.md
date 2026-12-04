# C-Core 55 KB SRAM 代码块（0x020DAC60 / 0x01002400）静态解析

* 生成：2026-12-04，子任务 **s-sram**（纯静态，零固件补丁）
* 工作目录：F:\gfx100s-emulator\pentax
* 镜像：`_analysis/p0_image.bin`（16,838,656 B，基址 0x02000000，sha256 1b87bf35…14cfc）
* 目标区间：**image 0x020DAC60 .. 0x020E84F8 = 0xD898 = 55,448 B**，运行时别名 **0x01002400 .. 0x0100FC98**
  （别名换算：`sram = 0x01002400 + (img - 0x020DAC60)`；下文一律给两边）
* 未改动 k3ii/、tests/、docs/，也未改镜像任何字节；全部结论来自反汇编 + 镜像数据 + 模拟器自带设备模型/团队既有笔记的交叉引用

---

## 0. 结论先行（6 条）

### 结论 1【实测】blob 是纯 ARM（ARMv5TE），**不含 Thumb**
全 13,862 个字中 13,861 个可解码（唯一不可解码字在 0x020DEE6C = 0xFFFF0000，属字面量池数据）。
**0 条 `blx imm` 的 bit0=1 证据**；只有 14 条 `blx reg`（对象方法间接调用，见 §3.4 的 vtable，指针全为偶地址）。
⇒ 不需要补 Thumb 扫描。【实测】0x001030A5 那个奇数指针是**数据指针**（0x020E8330 `ldr r0,=0x001030A5` / 0x020E8334 `ldrb r0,[r0]` → 读 RAM **0x001030A5** 这个字节 = S2 段偏移 0x11），不是 Thumb 函数。

### 结论 2【实测】**`bl 0x020DAF00` 返回的字节来自硬件寄存器，不是 RAM 影子缓存**
证据链（§4 有逐指令版）：

    [dev+0x4C] = P                                     ; 一个"寄存器指针对象"
    *(u8 *)0x40006064                                  ; = 0xC0001F20（片上 SRAM 影子缓冲，只在 set/clr 路径用）
    P->0x1C : byte   (控制：bit7=启动 / bit0..4=相位)
    P->0x24 : byte   (状态：bit2 = 忙/完成)
    P->0x2C : u16    (数据寄存器)
    0x020DAF00 = 置 bit7(P+0x1C); 写 0 到 u16(P+0x2C);
                 轮询 bit2 of byte(P+0x24) 直到 0;
                 返回 (*(u16*)(P+0x2C) & 0xFF)

即 **返回值 = `ldrh` 读回的硬件数据寄存器低 8 位**（0x020DC9E0：`ldr r0,[r0,#0x2c]; ldrh r0,[r0]; and r0,r0,#0xff`），
**不是**从 RAM 影子缓存算出来的。RAM 影子缓存（0xC0001F20）只用于**位写路径**（set/clr/write 先改影子再下发，§5）。

### 结论 3【实测】**"数据寄存器地址"从来不在 blob 里，它是运行期从资源注册表查出来的指针**
blob 内**没有任何**把 (port, bank, bit) 算成 MMIO 地址的算术。全部位访问都走：
`obj 字段里存的绝对指针` → `ldr r0,[r0,#0xNN]` → `ldrb/strb [r0]`，而**位号是焊死在访问函数里的**（如 0x020DCE70 恒取 bit2）。
这些指针字段由两条路填入：

1. **`0x030FF510(handle, 资源 id)` 直接查表**（0x020DB4F0：id = 0xA7 / 0x2E / 0x2F / 0x5D / **0x10F** / 0xE0 / 0x30 / 0x29 / 0x6D / 0x111 / 0x97 → dev+0x4C…0x74）；
2. **从 12 字节描述符拷贝**（0x020DC884：`obj[0x0C..0x38] = src[0x0C..0x38]`，源描述符由 0x020B6B04…0x020B6B6C 那 14 个 1 条指令的 setter 填，值可以是"pin 号"也可以是"某 RAM 字节的地址"）。

**`0x030FF510` 位于 0x030FF510 > 镜像末 0x0300F000，不在 p0_image.bin 里** ⇒ 具体地址数值在本镜像内**不可静态求得**【未知】。
（镜像内已有的注册表本体被找到了，见结论 4 与 §7.3。）

### 结论 4【实测】**掩码在镜像里是硬常量，两处**
1. **开关号表 0x020BE3F0**：50 项 × **8 字节 {u32 group; u32 mask}**（id 0x00..0x31，group 0..0x0A）。
   这是 CMatrixSwitchService 的"开关号 →（组，掩码）"表（dump 见 §7.1；与 _analysis/s1_keypath.md 的结论一致，本轮独立复核）。
2. **12 字节"位单元(cell)"对象**（0x020DB494 创建）：`+0 vptr / +4 0 / +5 使能 / +6 标志 / +7 port / +8 sub / +9 grp / +0xA mask`。
   0x020DB4F0 用**立即数**批量创建 15 个，掩码序列就是 1,2,4,8 / 0x10,0x20,0x40,0x80 这种"同一 8 位口逐位"的形态（§7.2 全表）。

### 结论 5【实测】0x4000_xxxx 那一块是**被启动表 memcpy/memset 初始化的内存窗口**，不是普通寄存器文件
启动表 0x020D5258 的三项：

| 项 | 源 | 目标 | 长度 |
|---|---|---|---|
| [3] | 0x020DA31C | **0x40006000** | 0x944 |
| [6] | memset | **0x40006944** | 0xA484 |
| [7]/[8] | memset | 0x40108000 | 0x29A0 / 0x210 |

且 0x40006064 的**初值就写在被 memcpy 的源里**：image[0x020DA380] = **0xC0001F20**（= 片上 SRAM 地址），
0x40006068/6C/70 = 0xC0001F40 / 0xC0001F48 / 0xC0001F50，0x40006074 = 0x40090058，0x40006078 = 0（运行期被 0x020DB494 改写成"pin 0x138 对象"）。

    0x020DB4F0:  ldr r1,=0x40006064 / str r0,[r1,#0x14]   → *(u32*)0x40006078 = pin 0x138 对象
    0x020DAEA0:  ldr r0,=0x40006064 / ldr r0,[r0] / ldrb r0,[r0,r4] / strb → 读写 *0xC0001F20

⇒ 0x40006064 是"指向影子字节数组的指针槽"，值来自启动表；0x40006078 是"当前位单元驱动对象指针槽"。两者都在内存里，**不是普通 MMIO 数据寄存器**。

### 结论 6【实测】blob 与镜像外代码耦合很重，本 blob 只是"驱动/工具库"，不含硬件地址表
* blob 内 1,653 条 `bl/blx`；**1,208 处** `bl` 的目标落在 SRAM 窗口（来自镜像 326 个不同入口）——说明 blob 是被 C-Core 正常代码普遍调用的共享库。
* blob 向外调 `0x030FF2A8 / 0x030FF304 / 0x030FF340 / 0x030FF460 / 0x030FF510 / 0x030FF8E8 / 0x031050BC / 0x031050D4 / 0x03171F00 / 0x03171F30 / 0x03183458 / 0x03183F7C / 0x0318448C / 0x0318AE08` 等（全部 > 0x0300F000，**不在本镜像**）。
* 因此"GPIO 数据寄存器地址"这一层的最深一跳（资源 id → 地址）在本镜像中**缺失**，只能用**语义等价关系**表达：`dev+0x4C 等的值 == 注册表[id].obj`。

---

## 1. 映射验证与方法

| 事实 | 证据 |
|---|---|
| image 0x020DAC60…+0xD898 → 0x01002400 | 启动表项 `0x020D5298: memcpy(src=0x020DAC60, dst=0x01002400, len=0xD898)`（sram_loadmap.py）【实测】 |
| 别名换算正确 | 0x020DAF38 反汇编逐条等于任务书给的 `push {r4,r5,r6,lr} / mov r4,r1 / mov r5,r0 / bl 0x020DAE24 …`（sram_disasm.py "校验"段）【实测】 |
| 全区间 ARM 线性扫描 | 13,862 字 / 13,861 解码 / 1 不可解码【实测】 |
| 字面量池 | 29 段共 236 B；110 条 `ldr rX,[pc,#d]`，59 个不同目标【实测】 |

方法：capstone 5.0.7（ARM 模式，逐字强行推进，遇非法字不中断）+ 自写"线性扫描 + 常量传播"注释器
（`_analysis/sram_annot.py`：解析 pc 相对池值、把 `ldr rX,[pc,…]`/`mov/add/sub` 链算成绝对地址、把 MMIO 归类）。
函数边界聚合规则：入口 = {push/stmdb 带 lr} ∪ {bl 目标} ∪ {池/表里指向 blob 的指针} ∪ {外部 bl 落入 SRAM 窗口的目标}；
body 末端 = 该段内最后一条终结指令（`bx lr` / `pop {…,pc}` / `b`）。

---

## 2. blob 结构总览

| 指标 | 数值【实测】 |
|---|---|
| 长度 / 字 | 0xD898 = 55,448 B / 13,862 |
| push{…lr} 函数 | **270** |
| 候选入口合计（含 bl 目标/表指针） | 731 |
| blob 内 bl/blx | 1,653 |
| 镜像代码 `bl` 进 SRAM 窗口 | 1,208 处 / 326 个入口 |
| 既无 in-blob 调用者也无外部调用者的 prologue 函数 | 109（虚表/对象方法） |
| 最大函数 | 0x020E1358（2,324 B） |

### 2.1 前 30 个函数（按地址）

| # | 入口(image) | 入口(SRAM) | body | in-blob 调用者 | 外部调用者 | 首指令 / 角色 |
|---|---|---|---|---|---|---|
| 1 | 0x020DAC74 | 0x01002414 | 76 | 0 | 0 | 冷启动/复位序列（调 0x020E80D4、0x020E80F8、延时、清 0x40006068/6C/70 指向的字节）|
| 2 | 0x020DACD8 | 0x01002478 | 104 | 1 | 0 | **提交/刷新(commit)**：一串 [dev+0x4C] 寄存器操作 + 0x020DACC0 + b 0x03171F30(dev+0x78, dev+0x9D) |
| 3 | 0x020DAD40 | 0x010024E0 | 60 | 12 | 0 | **选通+触发(select)**：[dev+0x4C] 三连（置bit7 / 写u16 / 轮询bit2）|
| 4 | 0x020DAD7C | 0x0100251C | 168 | 2 | 0 | 就绪握手（写 0 到 *0xC0001F48、轮询 *0xC0001F40；超时 0x100000 次）|
| 5 | 0x020DAE24 | 0x010025C4 | 124 | 7 | 0 | 复位端口 + dev[0x9D] = 0x03171F00(dev[0x78]) |
| 6 | **0x020DAEA0** | **0x01002640** | 96 | 12 | 3 | **置位 set(dev, idx, mask)**：影子字节 |= mask 并下发 |
| 7 | **0x020DAF00** | **0x010026A0** | 56 | 2 | 0 | **收字节**：返回 (*(u16*)(P+0x2C))&0xFF |
| 8 | **0x020DAF38** | **0x010026D8** | 76 | 3 | 2 | **读 1 字节（按键采样点）**：读硬件字节并缓存到 dev+0x7C+idx |
| 9 | **0x020DAF84** | **0x01002724** | 96 | 2 | 1 | **清位 clr(dev, idx, mask)**：影子字节 &= ~mask |
| 10 | 0x020DAFE4 | 0x01002784 | 148 | 1 | 1 | 读 idx=2,3,4 并组装 dev[0x98]/[0x99]/[0x9C] |
| 11 | **0x020DB078** | **0x01002818** | 84 | **58** | 12 | **写字 write(dev, idx, val)**：影子字节 = val（blob 内被调最多）|
| 12 | 0x020DB0CC | 0x0100286C | 500 | 1 | 0 | 位操作组合例程 |
| 13 | 0x020DB2C0 | 0x01002A60 | 56 | 1 | 0 | — |
| 14 | 0x020DB2FC | 0x01002A9C | 56 | 1 | 0 | — |
| 15 | 0x020DB334 | 0x01002AD4 | 252 | 0 | 0 | 对象方法（内部 ldr r1,[obj]; ldr r1,[r1,#0x10]; blx = 虚调用）|
| 16 | **0x020DB494** | **0x01002C34** | 92 | 15 | 0 | **创建 12 B 位单元 cell**（vptr=0x00103068；写 *(u32*)0x40006078 = pin 0x138 对象）|
| 17 | **0x020DB4F0** | **0x01002C90** | 580 | 0 | 1 | **该驱动类构造函数**（唯一外部调用点 0x02027EB4）|
| 18 | 0x020DB894 | 0x01003034 | 32 | 0 | 0 | 虚表成员 |
| 19 | 0x020DB8B4 | 0x01003054 | 464 | 1 | 0 | — |
| 20 | 0x020DBA9C | 0x0100323C | 52 | 1 | 0 | — |
| 21 | 0x020DBAD0 | 0x01003270 | 56 | 0 | 1 | — |
| 22 | 0x020DBB08 | 0x010032A8 | 84 | 1 | 0 | — |
| 23 | 0x020DBB5C | 0x010032FC | 28 | 1 | 0 | — |
| 24 | 0x020DBB78 | 0x01003318 | 136 | 0 | 2 | — |
| 25 | 0x020DBC00 | 0x010033A0 | 28 | 0 | 1 | — |
| 26 | 0x020DBC30 | 0x010033D0 | 92 | 0 | 0 | 虚表成员 |
| 27 | 0x020DBC8C | 0x0100342C | 108 | 0 | 0 | 虚表成员 |
| 28 | 0x020DBCF8 | 0x01003498 | 104 | 0 | 0 | 虚表成员 |
| 29 | 0x020DBD7C | 0x0100351C | 168 | 4 | 0 | — |
| 30 | 0x020DBE24 | 0x010035C4 | 56 | 0 | 0 | 虚表成员 |

完整 731 条候选入口 / 270 条 prologue 见 `_analysis/sram_funcs.json` 与 `_analysis/sram_disasm.txt`
（表尾附字面量池明细与覆盖检查：**全 blob 0 空洞**）。

### 2.2 被调用最多的 15 个（热点 = API 形状的强证据）

    0x020DB078  58 in-blob / 12 ext   write(dev,idx,val)
    0x020DC7E8  30 / 1
    0x020E01A4  26 / 0
    0x020DF634  17 / 0
    0x020DB494  15 / 0                 newCell(port,sub,grp,mask,flag)
    0x020DAD40  12 / 0                 select(dev, x)
    0x020DAEA0  12 / 3                 set(dev,idx,mask)
    0x020DC59C  10 / 0
    0x020E5FD4  10 / 0
    0x020E6F68  10 / 0
    0x020E6F20   9 / 0
    0x020DC570   8 / 0
    0x020DE45C   8 / 0
    0x020E6D00   8 / 0
    0x020DAE24   7 / 0                 resetPort(dev)

---

## 3. 关键函数的语义（逐条实测）

### 3.1 0x020DAF38（= 0x010026D8，"读开关状态"入口）

    0x020DAF38  push {r4,r5,r6,lr}
    0x020DAF3C  mov  r4,r1          ; idx（调用点恒 0）
    0x020DAF40  mov  r5,r0          ; dev
    0x020DAF44  bl   0x020DAE24     ; 复位端口 + dev[0x9D]=f(dev[0x78])
    0x020DAF48  mov  r0,r5
    0x020DAF4C  bl   0x020E80B0     ; ldr r0,[r0,#0x58]; b 0x031050D4  ← 镜像外 thunk
    0x020DAF50  mov  r1,r4
    0x020DAF54  mov  r0,r5
    0x020DAF58  bl   0x020DAD40     ; select(dev, idx)  ← 选通第 idx 路
    0x020DAF5C  mov  r0,r5
    0x020DAF60  bl   0x020DAF00     ; ★ 收字节（返回值 = 硬件数据寄存器低 8 位）
    0x020DAF64  add  r4,r4,r5
    0x020DAF68  strb r0,[r4,#0x7c]  ; dev[0x7C+idx] = 结果（RAM 缓存）
    0x020DAF6C  mov  r0,r5
    0x020DAF70  bl   0x020E80A8     ; ldr r0,[r0,#0x58]; b 0x031050BC  ← 镜像外 thunk
    0x020DAF74  mov  r0,r5
    0x020DAF78  bl   0x020DACD8     ; commit(dev)
    0x020DAF7C  ldrb r0,[r4,#0x7c]  ; 返回缓存值（== 硬件读回值）
    0x020DAF80  pop  {r4,r5,r6,pc}

* 参数：r0=dev（0x020DB4F0 造出来的对象），r1=索引。返回：r0 = 该路 8 位状态字节。
* 读内存：0x020DAF00 内部的 P+0x1C/0x24/0x2C，其中 P = [dev+0x4C]。
* 读 MMIO：无直接字面量；只有经 P 的间接访问（P 的字段值即地址）。
* 0x020E80A8 / 0x020E80B0 是 **2 条指令的 thunk**（不是设备访问）：
  `0x020E80B0: ldr r0,[r0,#0x58]; b 0x031050D4`、`0x020E80A8: ldr r0,[r0,#0x58]; b 0x031050BC`（目标都在镜像外）。

### 3.2 0x020DAF00（= 0x010026A0，"收字节"）

    0x020DAF00  push {r4,lr}
    0x020DAF04  mov  r4,r0
    0x020DAF08  ldr  r0,[r0,#0x4c]  ; P
    0x020DAF0C  bl   0x020DCFD4     ; *(u8*)(P+0x1C) |= 0x80      ← 启动/片选
    0x020DAF10  ldr  r0,[r4,#0x4c]
    0x020DAF14  mov  r1,#0
    0x020DAF18  bl   0x020DCC60     ; *(u16*)(P+0x2C) = 0         ← 数据寄存器清零
    0x020DAF1C  ldr  r0,[r4,#0x4c]  ; loop:
    0x020DAF20  bl   0x020DCE70     ; r0 = (*(u8*)(P+0x24) >> 2) & 1   ← 状态 bit2
    0x020DAF24  cmp  r0,#0
    0x020DAF28  beq  0x020DAF1C     ; 等到 0
    0x020DAF2C  ldr  r0,[r4,#0x4c]
    0x020DAF30  pop  {r4,lr}
    0x020DAF34  b    0x020DC9E0     ; return *(u16*)(P+0x2C) & 0xFF   ← 读回数据

0x020DCFD4 / 0x020DCC60 / 0x020DCE70 / 0x020DC9E0 属于 blob 0x020DC9CC–0x020DD57C 那一族
**"寄存器位访问器库"**（约 90 个 8 字节小函数，模式统一）：

    0x020DCFD4  ldr r0,[r0,#0x1c]; ldrb r1,[r0]; orr r1,r1,#0x80; strb r1,[r0]; bx lr
    0x020DCC60  ldr r0,[r0,#0x2c]; strh r1,[r0]; bx lr
    0x020DCE70  ldr r0,[r0,#0x24]; ldrb r0,[r0]; and r0,r0,#4; lsr r0,r0,#2; bx lr
    0x020DC9E0  ldr r0,[r0,#0x2c]; ldrh r0,[r0]; and r0,r0,#0xff; bx lr

⇒ **P 是一个"字段即指针"的对象**：P+0x1C/0x20/0x24/0x28 各指向一个 byte 寄存器，P+0x2C/0x30/0x34/0x38 各指向一个 u16 寄存器，
P+0x3C..0x42 是就地 u16 影子，P+0x44 指针，P+0x78 = 0x10 常量，P+0x48..0x77 是 0x30 字节就地缓冲（0x020DC884 的清零循环）。
这与团队既有结论"对象里 +0x18 指向控制寄存器、+0x1C 指向状态寄存器"（k3ii/devices/codecbus.py）**同构**。

### 3.3 0x020DAE24（复位端口 + 读回状态）

    0x020DAE2C  ldr  r0,[r0,#0x78]; bl 0x03171F00  → dev[0x9D] = 返回值   ; 读一次状态字节
    0x020DAE3C  bl   0x020DAD7C                    ; 就绪握手（超时保护）
    然后对 [dev+0x4C] 依次调 0x020DD4B4/0x020DD4DC/0x020DD54C/0x020DD57C/
    0x020DD524/0x020DD4FC/0x020DCBF4(,0xC)/0x020DCD38/0x020DCCD8/0x020DD49C/0x020DD53C

即 **"清标志位 → 设工作模式 → 置位使能"** 的复位序列（每个调用的位/寄存器见 §3.2 表）。
0x020DAD7C 里出现的 `cmp r2,#0x100000` 是唯一"立即数 0x00100000"，用作超时计数，**不是地址**。

### 3.4 位单元 cell 对象（12 B，vtable = 0x00103068 → image 0x020D9A44）

    0x020DB494(desc, port=r1, sub=r2, grp=r3, mask=[sp], flag=[sp+4]):
      desc = 0x03183F7C(0xC)        ; 分配 12 字节
      desc[0]    = 0x00103068       ; vptr（RAM 地址，镜像 0x020D9A44）
      desc[4]    = 0
      desc[5]    = (port == 7)      ; 使能标志
      desc[6]    = flag
      desc[7]    = port
      desc[8]    = sub
      desc[9]    = grp
      desc[0xA]  = mask
      *(u32*)0x40006078 = 0x030FF510(0x030FF460(), 0x138)   ; 绑定"当前位单元驱动对象"
      return desc

vtable 0x00103068 的 11 项全部落在 blob 内（**这是 blob 的入口表**）：

| 槽 | SRAM | blob | 语义 |
|---|---|---|---|
| 0 | 0x0100F8C0 | 0x020E8120 | thunk |
| 1 | 0x0100F8B0 | 0x020E8110 | thunk |
| 2 | 0x010039D8 | 0x020DC238 | 按 desc[5]/desc[4] 派发到 vtable[0x10/0x14/0x18] |
| 3 | 0x01003A04 | 0x020DC264 | 同上（0x1C/0x14/0x10）|
| 4 | 0x01003A30 | 0x020DC290 | 0x020DAEA0(*(u32*)0x40006078, desc[7], desc[0xA]) → **set** |
| 5 | 0x01003A44 | 0x020DC2A4 | 0x020DAF84(…, desc[7], desc[0xA]) → **clr** |
| 6 | 0x01003A58 | 0x020DC2B8 | set（desc[5] 为 0 时直接返回）|
| 7 | 0x01003A78 | 0x020DC2D8 | set |
| 8 | 0x01003A98 | 0x020DC2F8 | set |
| 9 | 0x0100F8A8 | 0x020E8108 | thunk |
| 10 | 0x01003ABC | 0x020DC31C | notifier |

⇒ **关键结构**：cell 只存 (port, mask) 两个字节；真正的硬件对象由 `*(u32*)0x40006078` 提供。
这一格是 `0x030FF510(handle, 0x138)` 写进去的（0x020DB4F0 造每个 cell 时都会刷新它）。

---

## 4. 0x020DAF00 取值来源：完整证据链

| 步 | 证据（地址/指令） | 结论 |
|---|---|---|
| 1 | 0x020DAF08 `ldr r0,[r0,#0x4c]` | 取子对象 P |
| 2 | 0x020DAF0C → 0x020DCFD4 `ldr r0,[r0,#0x1c]; ldrb; orr #0x80; strb` | P+0x1C 是**指针**，写一个 byte 寄存器（bit7=启动）|
| 3 | 0x020DAF18 → 0x020DCC60 `ldr r0,[r0,#0x2c]; strh r1,[r0]` | P+0x2C 是**指针**，u16 数据寄存器；写 0 |
| 4 | 0x020DAF20 → 0x020DCE70 `ldr r0,[r0,#0x24]; ldrb r0,[r0]; and #4; lsr #2` | P+0x24 是**指针**，读状态 byte 的 bit2（忙/完成）|
| 5 | 0x020DAF34 → 0x020DC9E0 `ldr r0,[r0,#0x2c]; ldrh r0,[r0]; and #0xff` | **返回值就是 *(u16*)(P+0x2C) 的低 8 位** |
| 6 | P 从哪来？dev+0x4C 由 0x020DB4F0 (0x020DB5B4) 写成 `0x030FF510(handle,0x10F)` | P 是**注册表对象**，不是 blob 里造的 |
| 7 | 0x030FF510 > 0x0300F000 = 镜像末 | 该函数**不在 p0_image.bin**，地址值无法静态求出【未知】 |
| 8 | 同族对象由 blob 自己造的例子在 0x020DC884：`obj[0x1C]=src[0x0C] … obj[0x2C]=src[0x1C]`，src 由 0x020B6Bxx setter 填 | 说明 P 的字段内容就是"寄存器地址"，来源是**上层配置描述符** |

**判定**：`0x020DAF00` 的返回值 = **硬件寄存器读回值**（经 P+0x2C 这个指针）。
**RAM 影子缓存（0xC0001F20）与它无关**；影子缓存只被 §5 的 set/clr/write 三条路径读写。

---

## 5. 影子缓存与"位写"协议（0x020DAEA0 / 0x020DAF84 / 0x020DB078）

    set(dev, idx, mask)   0x020DAEA0:
      0x020DAE24(dev)                          ; 复位/预处理
      0x020E80B0(dev)                          ; 外部 thunk
      0x020DAD40(dev, idx|0x80)                ; 选通：最高位 0x80 被置上
      r6 = 0x40006064;  p = *(u32*)r6          ; p = 0xC0001F20（启动表给的）
      p[idx] |= mask                           ; 读-改-写影子字节
      0x020DAD40(dev, p[idx])                  ; 把新值送给硬件
      p[idx] = p[idx]                          ; 再写回影子
      0x020E80A8(dev);  0x020DACD8(dev)        ; 收尾 + commit

    clr(dev, idx, mask)   0x020DAF84:  同上，但 p[idx] &= ~mask
    write(dev, idx, val)  0x020DB078:  不读旧值，直接 p[idx] = val（58 个 blob 内调用者）

* 影子基址：`*(u32*)0x40006064` = **0xC0001F20**【实测，启动表 image[0x020DA380]】；0x1C 个字节（0x020DB624 循环清 0x1C 次）。
* dev+0x7C .. 0x97 是同尺寸的**读缓存**（0x020DAF38 写、0x020DB078 不碰）。
* dev+0x98/0x99/0x9A/0x9B/0x9C/0x9D/0x9E：状态字节（构造函数清零；0x020DAFE4 组装 0x98/0x99/0x9C；0x020DACC0 清 0x9B）。
* `0x020DACC0`：dev[0x9B]=0 且 *(u8*)(0xC0001F48)=0（0xC0001F48 = *(u32*)0x4000606C，启动表给的）。
* `0x020DAD7C`：对 0xC0001F40 / 0xC0001F48 做"写 0 → 轮询非 0"的握手，超时阈值 0x100000 次。

---

## 6. MMIO / 外设地址字面量表（blob 全量）

### 6.1 指令里的字面量池（`ldr rX,[pc,#d]`，共 59 个不同目标，MMIO 的只有这些）

| 值 | 出现指令（image 地址） | 用途（实测） |
|---|---|---|
| **0x40006064** | 0x020DAC90, 0x020DACC8, 0x020DAD94, 0x020DAEC8, 0x020DAFAC, 0x020DB0AC, 0x020DB380, 0x020DB4E0, 0x020DB61C, 0x020DBAF4, 0x020DBCB8, 0x020DBD24, 0x020DBD6C, 0x020DC298, 0x020DC2AC, 0x020DC2CC, 0x020DC2EC, 0x020DC300, 0x020DC324, 0x020DC34C | 指针槽：*(u32*)0x40006064 = 0xC0001F20（影子字节数组）；+4/+8/+0xC/+0x14 = 0xC0001F40/48/50 与 0x40006078 |
| 0x40006068 / 6C / 70 | 0x020DAC98 / 0x020DACA4 / 0x020DACAC（经 +4/+8/+0xC 偏移） | 0xC0001F40 / 0xC0001F48 / 0xC0001F50 处的 byte 寄存器 |
| **0x40006298** | 0x020E1EE4, 0x020E20B0, 0x020E2258, 0x020E241C, 0x020E26D8 | 0x40006000 块的 +0x298 处（8 个连续 byte）|
| 0x4000629A/9B/9C/9D/9E/9F | 0x020E1EEC…0x020E1F08（8 连写）、0x020E20B8/0x020E2260/0x020E2424、0x020E82A4…0x020E8314 | 同上 8 字节窗口的逐字节访问 |
| **0x4000B9D4 / 0x4000BA28 / 0x4000BA7C / 0x4000BAD0** | 0x020E1F0C / 0x020E1F18 / 0x020E1F24 / 0x020E1F30 | 4 个地址，**间距恰好 0x54**（0x54 = USIO 的 DR 偏移；含义【未知】）|
| **0xD0002000** | 0x020DD6F8, 0x020DD880, 0x020DDA78, 0x020DDB74, 0x020DDCBC, 0x020DDF38 | 团队已定位的 **GPIO 块**（5 bank × 0x100，port p = +4p）【交叉引用 _research/ep_notes_hw_soc.md §2.5】|
| 0xD000201C / 0xD000202C | 0x020DD700 / 0x020DD888 | 同块 +0x1C / +0x2C |
| **0x30080000** | 0x020DDB88, 0x020DDCDC, 0x020DDF4C | 团队已定位的 **USIO** 串口块【交叉引用 k3ii/devices/usio.py】|
| 0x00102800…0x00103B00（约 20 处） | 见 sram_mmio.txt | **不是 MMIO**：C-Core 初始化数据段指针（§7.5）|

### 6.2 指令立即数
blob 内**唯一** ≥0x1000000 的立即数是 0x00100000（`cmp r2,#0x100000`，0x020DADAC / 0x020DADE8，超时计数）。
⇒ **blob 不含任何 mov rX,#0x4xxxxxxx 形式的设备基址**。地址全部来自指针对象/启动表。

### 6.3 启动表把什么写进了 0x40006000 块（0x020D5258 表）

| # | fn | src | dst | size | 判读 |
|---|---|---|---|---|---|
| 0 | memcpy | 0x020D91DC | 0x00102800 | 0x894 | C-Core 的 .data（含 vtable、表）|
| 1 | memcpy | 0x020D9A70 | 0x00103094 | 0xF4 | C-Core 数据/表 |
| 2 | memcpy | 0x020D9B64 | **0x40004000** | 0x7B8 | ARM 指令流（首字 E12FFF1E = bx lr）|
| 3 | memcpy | **0x020DA31C** | **0x40006000** | **0x944** | 指针/参数块（0x40006064 初值 = 0xC0001F20）|
| 4 | memcpy | 0x020DAC60 | 0x01002400 | 0xD898 | **本 blob** |
| 5 | memcpy | 0x020D9B64 | 0x00103188 | 0x978 | 同一段 ARM 指令流也进 CPU 可执行 RAM |
| 6 | memset | — | 0x40006944 | 0xA484 | **资源注册表**（12 B/项，§7.3）|
| 7/8 | memset | — | 0x40108000 | 0x29A0 / 0x210 | 清零 |

---

## 7. 描述符 / 表结构清单（本轮最想要的东西）

### 7.1 8 字节项 {group, mask} —— 开关号表 @ image **0x020BE3F0**，50 项

    struct { u32 group; u32 mask; } sw[0x32];   // 0x020BE3F0 .. 0x020BE580

| id | grp | mask | id | grp | mask | id | grp | mask | id | grp | mask |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0x00 | 0 | 0x01 | 0x0D | 2 | 0x10 | 0x1A | 4 | 0x40 | 0x27 | 7 | 0x01 |
| 0x01 | 0 | 0x02 | 0x0E | 2 | 0x80 | 0x1B | 4 | 0x80 | 0x28 | 7 | 0x02 |
| 0x02 | 0 | 0x04 | 0x0F | 3 | 0x01 | 0x1C | 5 | 0x01 | 0x29 | 7 | 0x04 |
| 0x03 | 0 | 0x08 | 0x10 | 3 | 0x02 | 0x1D | 5 | 0x02 | 0x2A | 7 | 0x40 |
| 0x04 | 0 | 0x10 | 0x11 | 3 | 0x04 | 0x1E | 5 | 0x10 | 0x2B | 7 | 0x80 |
| 0x05 | 0 | 0x20 | 0x12 | 3 | 0x08 | 0x1F | 5 | 0x20 | 0x2C | 8 | 0xFF |
| 0x06 | 0 | 0x80 | 0x13 | 3 | 0x10 | 0x20 | 5 | 0x40 | 0x2D | 9 | 0xFF |
| 0x07 | 1 | 0x01 | 0x14 | 3 | 0x20 | 0x21 | 5 | 0x80 | 0x2E | 0x0A | 0x04 |
| 0x08 | 1 | 0x02 | 0x15 | 3 | 0x40 | 0x22 | 6 | 0x0F | 0x2F | 0x0A | 0x08 |
| 0x09 | 1 | 0x04 | 0x16 | 3 | 0x80 | 0x23 | 6 | 0x10 | 0x30 | 0x0A | 0x10 |
| 0x0A | 1 | 0x10 | 0x17 | 4 | 0x01 | 0x24 | 6 | 0x20 | 0x31 | 0x0A | 0x20 |
| 0x0B | 1 | 0x20 | 0x18 | 4 | 0x02 | 0x25 | 6 | 0x40 | | | |
| 0x0C | 2 | 0x0F | 0x19 | 4 | 0x20 | 0x26 | 6 | 0x80 | | | |

引用点（字扫描）：**0x02075178 / 0x0209C204 / 0x0209D2E4**（后两个在 CMatrixSwitchService 里）。
与 _analysis/s1_keypath.md 的"开关号 →（组，掩码）8 B/项 50 项"完全一致，**本轮独立复核**。

### 7.2 12 字节"位单元(cell)"对象 —— 由 0x020DB494 批量创建

    struct cell {            // 12 B, 0x03183F7C(0xC) 分配
      void *vptr;   // +0x00 = 0x00103068 (RAM) -> 镜像 0x020D9A44, 11 项 vtable 全在 blob
      u8    pad;    // +0x04 = 0
      u8    en;     // +0x05 = (port==7)
      u8    flag;   // +0x06 = [sp+4]
      u8    port;   // +0x07 = r1
      u8    sub;    // +0x08 = r2
      u8    grp;    // +0x09 = r3
      u8    mask;   // +0x0A = [sp]
    };

0x020DB4F0（构造函数）创建的 15 个 cell 及其 (port, sub, grp, mask, flag)【实测，逐条读 0x020DB64C..0x020DB87C】：

| cell | port | sub | grp | mask | flag | 存入 |
|---|---|---|---|---|---|---|
| 1 | 1 | 9 | 0x11 | 0x01 | 1 | dev+0x34 |
| 2 | 1 | 9 | 0x11 | 0x02 | 1 | dev+0x38 |
| 3 | 1 | 9 | 0x11 | 0x04 | 1 | dev+0x3C |
| 4 | 1 | 9 | 0x11 | 0x08 | 1 | dev+0x48 |
| 5 | 1 | 9 | 0x11 | 0x10 | 1 | dev+0x18 |
| 6 | 1 | 9 | 0x11 | 0x20 | 1 | dev+0x1C |
| 7 | 1 | 9 | 0x11 | 0x40 | 1 | dev+0x20 |
| 8 | 1 | 9 | 0x11 | 0x80 | 1 | dev+0x24 |
| 9 | 2 | 0x0A | 0x12 | 0x08 | 1 | dev+0x30 |
| 10 | 2 | 0x0A | 0x12 | 0x10 | 1 | dev+0x28 |
| 11 | 2 | 0x0A | 0x12 | 0x40 | 1 | dev+0x2C |
| 12 | 3 | 0x0B | 0x13 | 0x01 | 1 | dev+0x44 |
| 13 | 4 | 0x0C | 0x14 | 0x08 | 1 | dev+0x40 |
| 14 | 4 | 0x0C | 0x14 | 0x10 | 1 | dev+0x14 |
| 15 | 7 | 0x0D | 0x15 | 0x80 | 1 | dev+0x10 |

**8 个掩码 0x01/0x02/0x04/0x08/0x10/0x20/0x40/0x80 出现在同一 (port,sub,grp)=(1,9,0x11) 上** = 一个 8 位口的逐位枚举。
这就是"GPIO 数据寄存器地址 + 掩码"里的**掩码那一半**，形态是**代码里的立即数**（不是表）。

### 7.3 资源注册表（把 id 映射成对象）—— **0x40006944 + 12 × id**

    0x02026C00: return 0x40006944            ; 懒初始化，guard = *(u32*)0x40006040 & 1
    0x02026C48(base, id, obj):               ; id 必须 <= 0x13C
       rec = base + id*12                    ; add r1,r4,r4,lsl#1 ; add r6,r0,r1,lsl#2
       if rec 被占用 → 失败
       rec[+8] = obj                         ; 0x02026C3C: strne r1,[r0,#8]
    0x02026CB0(base, id): return rec[+8]     ; 按 id 取对象
    0x02026AA4(obj, id): 注册 + obj[+4] = id

⇒ **12 字节记录 {+0 ?, +4 = id, +8 = 对象指针}**，id 空间 0x00..0x13C（0x13D × 12 = 0xEE4 字节）。
**这才是"id → 对象"的桥**；blob 里的 `0x030FF510(handle,id)` 就是它的镜像外封装
（同族 0x030FF304/0x030FF340/0x030FF460）。

> 注意：**父任务假设的 "0x24 字节一项、+0 地址、+0x14 掩码、+0x1C 资源 id" 结构在 blob 与三块数据段里都不存在**。
> 本轮用严格条件（地址必须 ∈ 外设窗口/RAM 窗口，掩码 popcount ≤ 8）在 S1/S2/S3 三段与 blob 全量扫过，命中 0 条可信项；
> 0x24/0x1C/0x10 步长的宽条件扫描给出的 1000+ 命中全是代码/数字表噪声（见 _analysis/sram_desc.txt）。
> 真正存在的 3 种描述符是 §7.1（8 B）、§7.2（12 B）、§7.3（12 B）。

### 7.4 vtable / 函数指针表（都指向 blob）
| 表（RAM 地址） | 镜像 | 内容 |
|---|---|---|
| 0x00103068 | 0x020D9A44 | 11 项，全为 blob 函数（§3.4）|
| 0x00102E40 | 0x020D981C | 设备对象 vtable（0x020DB4F0 写进 dev[0]；dev+8 = 0x00102E5C）|
| 0x00102E78 | 0x020D9854 | 寄存器指针对象 vtable（0x020DC884 写进 obj[0]；obj+8 = 0x00102E98）|

### 7.5 0x0010xxxx 的来历（不是 MMIO）
| 镜像源 | 目标 RAM | 长度 | 内容 |
|---|---|---|---|
| 0x020D91DC | 0x00102800 | 0x894 | .data（vtable 0x00102E40/0x00102E78、表 0x00102CBC/0x00102F24…）|
| 0x020D9A70 | 0x00103094 | 0xF4 | 表（0x001030A4 起的字节数据）|
| 0x020D9B64 | 0x00103188 | 0x978 | **ARM 指令流**（首字 E12FFF1E = bx lr），与写 0x40004000 的是同一源 |

⇒ blob 池里的 0x0010xxxx 值都是**指向这些段的指针**，不是外设（sram_datadump.py 给完整映射）。

---

## 8. 直接回答任务书的两个问题

**Q1：`bl 0x020DAF00` 返回的字节从哪算出来？MMIO 还是 RAM 影子缓存？**
A：**硬件寄存器**。返回值 = `(*(u16*)(P+0x2C)) & 0xFF`，P = `[dev+0x4C]` 是"字段即指针"的寄存器对象；
等待条件是 `bit2 of *(u8*)(P+0x24)`。RAM 影子缓存（0xC0001F20）只在 set/clr/write 路径出现，与读回值无关。
【实测】证据见 §4 的 8 步表；`P+0x2C` 的**具体数值**取决于注册表 id 0x10F 的解析结果，**不在本镜像**【未知】。

**Q2：开关矩阵链里的"GPIO 数据寄存器地址"与"掩码"分别从哪来？**
A：
* **掩码**：两层都有明确来源 ——
  (a) 静态表 **0x020BE3F0**（50 × 8 B，{group, mask}）；
  (b) 12 字节 cell 的 **+0x0A 字节**（0x020DB4F0 里以立即数给出，1/2/4/8/0x10/0x20/0x40/0x80）。
* **地址**：**blob 内不存在**。它来自"资源 id → 对象"的注册表解析
  （`0x030FF510`，被 0x020DB4F0 用 id 0xA7/0x2E/0x2F/0x5D/**0x10F**/0xE0/0x30/0x29/0x6D/0x111/0x97 调用；
  被 0x020DB494 用 id **0x138**（写 *(u32*)0x40006078）调用）。
  注册表本体是 12 B/项的 `0x40006944 + 12*id`（§7.3），**但解析函数 0x030FF510 在 0x0300F000 之外**，
  所以**该地址的具体数值在本镜像内不可静态求出**【未知】。
* **影子缓存地址**（顺带）：`*(u32*)0x40006064` = **0xC0001F20**，来自启动表 image[0x020DA380]【实测】。

---

## 9. 【未知】清单

1. **0x030FF510 / 0x030FF460 / 0x030FF304 / 0x030FF340 / 0x030FF2A8 / 0x031050BC / 0x031050D4 / 0x03171F00 / 0x03171F30 / 0x03183F7C / 0x03183458 / 0x0318448C / 0x0318AE08** 的实现 —— 全部 > 0x0300F000（镜像末），**不在 p0_image.bin**。⇒ 资源 id → 寄存器地址 的最后一跳看不到。
2. **资源 id 0x10F / 0x138 / 0xA7 / 0x2E / 0x2F / 0x5D / 0xE0 / 0x30 / 0x29 / 0x6D / 0x111 / 0x97** 分别对应哪个外设/类。团队既有资料把 0x10E/0x10F 归给 I2C0/I2C1、0x111..0x116 归给 USIO 通道（_research/ep_notes_hw_soc.md §2）——**但 C-Core 的 id 空间是否与 A9 相同，本轮无证据**，不敢认定。
3. **0x40006000 块的物理归属**：它会收到 0x944 B 的 memcpy、被 memset 0xA484 B、内部还存指针与表，形态像内存；但是内部 RAM / 双口 RAM / 某 IP 的参数 RAM，本轮无法证明。
4. **0x4000B9D4 / BA28 / BA7C / BAD0** 这四个地址（间隔 0x54）的含义。0x54 恰好是 USIO 的 DR 偏移，但这只是数值巧合级证据。
5. **0x40006298–0x4000629F** 8 个连续 byte 的功能（在 0x40006000 块 +0x298..+0x29F）。
6. **0x020E1E.. 与 0x020E82.. 两段的功能语义**（前者一次性写 0x40006298..9F 8 个字节 + 4 个 0x4000B9D4 系地址；后者是 8 个单 bit 的 get/set）。
7. **0x020DC290 里 desc[9]（grp）字段是否被消费**：vtable 里只有 +7/+0xA 被直接传入，+8/+9 暂未看到读取点。
8. `0x020DAFE4` 组装的 dev[0x98]/[0x99]/[0x9C] 三个状态字节的语义。
9. 0x020DEE6C 那 1 个不可解码字（0xFFFF0000）—— 属字面量池数据（池 0x020DEE68: 00102EB4 0000FFFF 001028AC），非代码。

---

## 10. 复现命令

    $PY = 'C:\Users\16454\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'

    & $PY -u _analysis/sram_disasm.py   2>&1 | Out-File _analysis/sram_disasm.txt   -Encoding utf8   # 函数清单/池/覆盖
    & $PY -u _analysis/sram_annot.py --all                2>&1 | Out-File _analysis/sram_full_annot.txt -Encoding utf8
    & $PY -u _analysis/sram_annot.py --funcs '0x020DAF38,0x020DAF00,0x020DAE24,0x020E80B0,0x020E80A8,0x020DAD40,0x020DACD8' 2>&1 | Out-File _analysis/sram_annot_funcs.txt -Encoding utf8
    & $PY -u _analysis/sram_annot.py --range 0x020DC9CC 0x020DD5D0 2>&1 | Out-File _analysis/sram_lib.txt -Encoding utf8    # 寄存器访问器库
    & $PY -u _analysis/sram_annot.py --range 0x020DB4F0 0x020DB890 2>&1 | Out-File _analysis/sram_init1.txt -Encoding utf8   # 构造函数
    & $PY -u _analysis/sram_annot.py --img 0x02031380 0x02031500  2>&1 | Out-File _analysis/sram_img1.txt -Encoding utf8    # 描述符构建方
    & $PY -u _analysis/sram_annot.py --img 0x02026B40 0x02026D20  2>&1 | Out-File _analysis/sram_registry2.txt -Encoding utf8 # 注册表
    & $PY -u _analysis/sram_annot.py --mmio               2>&1 | Out-File _analysis/sram_mmio.txt -Encoding utf8           # 外设字面量表
    & $PY -u _analysis/sram_loadmap.py  2>&1 | Out-File _analysis/sram_loadmap.txt  -Encoding utf8   # 启动加载表
    & $PY -u _analysis/sram_desc.py     2>&1 | Out-File _analysis/sram_desc.txt     -Encoding utf8   # 描述符扫描(宽)
    & $PY -u _analysis/sram_desc2.py    2>&1 | Out-File _analysis/sram_desc2.txt    -Encoding utf8   # 描述符扫描(严)
    & $PY -u _analysis/sram_table.py    2>&1 | Out-File _analysis/sram_table.txt    -Encoding utf8   # 函数分档
    & $PY -u _analysis/sram_swtab.py    2>&1 | Out-File _analysis/sram_swtab.txt    -Encoding utf8   # 开关号表
    & $PY -u _analysis/sram_pinvtab.py  2>&1 | Out-File _analysis/sram_pinvtab.txt  -Encoding utf8   # cell vtable
    & $PY -u _analysis/sram_bootptr.py  2>&1 | Out-File _analysis/sram_bootptr.txt  -Encoding utf8   # 0x40006064 初值来源
    & $PY -u _analysis/sram_datadump.py 2>&1 | Out-File _analysis/sram_datadump.txt -Encoding utf8   # 0x0010xxxx 段

脚本（全部新增，未改动任何既有文件）：
`_analysis/sram_disasm.py` `_analysis/sram_annot.py` `_analysis/sram_loadmap.py` `_analysis/sram_desc.py`
`_analysis/sram_desc2.py` `_analysis/sram_table.py` `_analysis/sram_swtab.py` `_analysis/sram_pinvtab.py`
`_analysis/sram_bootptr.py` `_analysis/sram_datadump.py` `_analysis/sram_check1.py`

产物：`sram_disasm.txt sram_full_annot.txt sram_annot_funcs.txt sram_lib.txt sram_init1.txt sram_init2.txt sram_helper.txt
sram_mmio.txt sram_loadmap.txt sram_desc.txt sram_desc2.txt sram_table.txt sram_swtab.txt sram_pinvtab.txt sram_bootptr.txt
sram_datadump.txt sram_funcs.json sram_cells.txt sram_cells2.txt sram_creator.txt sram_callsite.txt sram_registry.txt
sram_registry2.txt sram_img1.txt sram_builder.txt`
