# S1 · 按键/开关状态采样点定位报告

生成时间：2026-12-01（本机）
工作目录：F:\gfx100s-emulator\pentax
镜像：`_analysis/p0_image.bin`（16,838,656 B，基址 0x02000000，偏移 = 地址 − 0x02000000）
固件补丁数：**0**（全部实验在模拟器侧用 Unicorn 钩子完成，未改 k3ii/、未改镜像）
本轮新增脚本（均可复现）：`_analysis/s1_*.py`

> 结论先说：**静态定位成功（精确到指令），动态验证失败**。
> 「采样按键/开关状态」的代码链已完整还原到指令级，但这条链在本模拟器可达的
> 任何状态下 **一次都没执行过**（跑到 1.2e9 条指令仍为 0）。因此无法满足
> 「改值 → PC 轨迹分叉」的判定标准。详见 §D/§E。

---

## A. 0x020D1xxx 那张表的结构

【实测】它 **不是** (name_ptr, id, vtable_ptr) 记录表，而是 **GCC RTTI 名字字符串簇 + 独立的 RTTI/vtable 块**。

### A.1 名字簇

* 起点 0x020D1074、终点约 0x020D2A00，长度约 6.5 KiB。
* 记录格式：`<十进制长度><名字>` 紧排，名字之间只隔 1 个 0x00，**没有指针对齐**。
  排序规则 = 先按长度升序，再按字典序。全部名字长度 ≥ 10（本例最短 CAeCorCalc）。
* 头部实录（0x020D1074 起）：
  `10CAeCorCalc\0 10CAeMv5Info\0 10CAeService\0 ...`（共 275 条）
* 目标名字的实测地址：

  | 名字 | 地址 | 长度 |
  |---|---|---|
  | INotifySwitch | 0x020D1389 | 13 |
  | CSwitchService | 0x020D1487 | 14 |
  | CSwitchInformation | 0x020D196A | 18 |
  | CMatrixSwitchService | 0x020D1B7D | 20 |
  | CSwitchServiceFactory | 0x020D1CE0 | 21 |
  | CSwitchInformationService | 0x020D217B | 25 |
  | ISwitch | 0x020D25E9 | 7（在另一段短名区） |

  （任务书给的 0x020D1489 / 0x020D1CE2 是字符串里 C 字母的地址；
  记录真正起点是前面那个长度数字，例如 0x020D1489−2 = 0x020D1487。）

* 【实测】每个名字在镜像里 **恰好被引用 1 次**，引用点是某个 _ZTI 结构的第 2 个字。
  例：CSwitchService → 引用点 0x020D05EC ⇒ _ZTI 对象在 0x020D05E8。

### A.2 RTTI / vtable 块

【实测】_ZTI 对象从 0x020D04xx 开始，第一个字是三张 C++ ABI typeinfo 虚表之一：

| 值 | 含义 |
|---|---|
| 0x020D5114 | &_ZTVN10__cxxabiv117__class_type_infoE+8（无基类） |
| 0x020D5124 | &_ZTVN10__cxxabiv120__si_class_type_infoE+8（单继承） |
| 0x020D5134 | &_ZTVN10__cxxabiv121__vmi_class_type_infoE+8（多继承，后接 flags/basecount/{type,offset_flags}） |

【实测】0x020D0000–0x020D5300 内共 **251 个 typeinfo 对象、223 个 vtable 组**。
vtable 组布局是标准 Itanium ABI：[offset-to-top][typeinfo][虚函数指针…]；
多继承时同一组的次级 vtable 的 offset-to-top 为负（−4/−8/−12）。
工具：`_analysis/s1_nametab.py`、`s1_types.py`、`s1_vt.py`、`s1_dump.py`。

---

## B. ISwitch / CSwitchService 的对象、虚表与采样链

### B.1 类型骨架（全部实测，由 vmi/si 基类表解出）

```
IService          0x020D0FD8   class  vtable 0x020D5038  (2 dtor + 3 纯虚)
IDriver           0x020D0F5C   class  vtable 0x020D4EFC
IFactory          0x020D0FD0   class  vtable 0x020D5018
ISwitch           0x020D0F64   class  vtable 0x020D4F18  (2 dtor + 6 纯虚)

INotifySwitch     0x020D0554   class  vtable 0x020D2E88
INotifyCommand    0x020D0644
INotifyCompletion 0x020D0918
CInterruptChainBase 0x020D09E0

CSwitchInformation        0x020D0964  si  : ISwitch
    vtable 0x020D3D14 = dtor 0x0209CF2C / 0x0209CF30,
                        6 个实现 0x0209D044 0x0209D09C 0x0209D0F8 0x0209D130 0x0209D168 0x0209D1A0

CMatrixSwitchService      0x020D0A88  vmi : IService@0, ISwitch@4
    primary   vtable 0x020D4070 (13 槽)
    secondary vtable 0x020D40AC (offset-to-top = -4, 8 槽 = ISwitch 的 2 dtor + 6 方法)

CSwitchService            0x020D05E8  vmi : IService@0, INotifyCommand@4,
                                            INotifyCompletion@8, CInterruptChainBase@12
    vtables 0x020D3178(10) / 0x020D31A8(-4) / 0x020D31C0(-8) / 0x020D31D4(-12)

CSwitchServiceFactory     0x020D0B48  si  : IFactory
    vtable 0x020D4294 = 0x0209BC10 0x0209BDC4 0x0209BC9C 0x0209BD30 0x0209BB70 0x0209BDB0
    单例取用 0x0209BC54（懒初始化 0x0209BC34），镜像内 20 个调用点
CSwitchInformationService 0x020D0D94  si  : IService   vtable 0x020D49F8 → 0x02074E04 起
```

【实测】CSwitchServiceFactory::create 在 **0x0209BC9C**：
new 0x2C → CMatrixSwitchService 构造 0x0209BEF0；new 0x30 → 0x0209D854；
new 0x134 → CSwitchService 构造 0x0209C40C；再用 0x02074C38 / 0x020B95A8 / 0x020B7B2C 接线。

### B.2 采样链（本报告的核心）

【实测】CMatrixSwitchService 对象布局（由 0x0209BDE4 构造 + 各方法读写推出）：

| 偏移 | 内容 |
|---|---|
| +0x00 | IService 虚表 |
| +0x04 | ISwitch 虚表 |
| +0x08 | 当前选中的「组」号 |
| +0x09..+0x0B | 组 0/1/2 的当前位图 |
| +0x0C..+0x0E | 按下 |
| +0x0F..+0x11 | 抬起 |
| +0x12..+0x14 | 变化沿 |
| +0x18 / +0x1C / +0x20 | 注册表 id 0x31 / 0x32 / 0x33 取到的 3 个驱动对象 |
| +0x24 | 注册表 id **0x138** 取到的 1 个驱动对象 |
| +0x28 | 常量表指针 **0x020BE3F0**（开关号 → (组, 掩码)，8 B/项，50 项） |

**采样主体 = 0x0209C02C（poll）**，逐组调用 **0x0209BFE8(this, group)**：

```
0x0209BFF4  bl  0x0209BE68      ; 选组：对 [this+0x18+4*g] 调 0x0202C874/0x0202C85C + 短延时
0x0209BFF8  ldr r0,[r4,#0x24]   ; 取 id=0x138 的驱动对象
0x0209BFFC  mov r1,#0
0x0209C000  bl  0x010026D8      ; ★ 真正的「读开关状态」调用，返回位图到 R0
0x0209C008  ldrb r2,[r1,#9]     ; 旧值
0x0209C00C  bic  r3,r2,r0 ; strb [r1,#0x0c]   ; 按下 = 旧 & ~新
0x0209C014  bic  r3,r0,r2 ; strb [r1,#0x0f]   ; 抬起 = 新 & ~旧
0x0209C018  eor  r2,r2,r0 ; strb [r1,#0x12]   ; 变化 = 旧 ^ 新
0x0209C024  strb r0,[r1,#9]                    ; 新值
```

ISwitch 的 6 个方法（CMatrixSwitchService 实现，均在次级虚表 0x020D40AC）：

| 槽 | thunk | 实现 | 语义（实测反汇编推出） |
|---|---|---|---|
| 2 | 0x0209C0F4 | **0x0209C0B4** | id<0x32 → table[id]=(g,bits)，g≥3 返回 0；返回 **(bits & state[g])==0 ? 1 : 0**（**取反**） |
| 3 | — | 0x020B9F88 | 未实现桩（与 0x020BA148 不同的另一个桩）【未知】语义 |
| 4 | 0x0209C138 | **0x0209C0FC** | (pressed[g] & bits) != 0 |
| 5 | 0x0209C17C | **0x0209C140** | (released[g] & bits) != 0 |
| 6 | 0x0209C1C0 | **0x0209C184** | (changed[g] & bits) != 0 |
| 7 | 0x0209C1FC | **0x0209C1C8** | 仅 id==0x0C：table[0x0C]=(2,0x0F)，返回 changed[2] & 0x0F 的符号扩展 |

【实测】开关号表 0x020BE3F0，50 项（id 0x00–0x31），组号范围 0–0x0A：

  * id 0x00–0x06 → 组 0；0x07–0x0B → 组 1；0x0C–0x0E → 组 2（0x0C 是 4 位 0x0F「特殊项」）
  * 0x0F–0x16 → 组 3；…；0x2C → 组 8（0xFF，8 位）；0x2D → 组 9（0xFF）；0x2E–0x31 → 组 0x0A
  * **但 poll（0x0209C02C）只遍历组 0/1/2**，读取器也拒收 g≥3 ⇒ 本机型只用 24 位。

【实测】CSwitchService 侧的总入口是 **0x0209C720**（不在任何虚表里，由 BL 调用）：
它 0x0209BFE8(inner=+0x98, group=1)、0x0209C0A0(inner, *(+0x80)) 拷 3 字节，
再把 byte[+0x80][5] | 0x93 组装成「开关状态字节」，并按 [r4+0x38]/[r4+0x1c]/[r4+0x18]
三个对象的状态清位，最后经 0x020B8DF8 发 INotifyCommand 通知。
→ 即：**按下/抬起的原始位来自 CMatrixSwitchService，最终被折叠成一个 8 位 UI 状态字节**。

### B.3 一个必须写进结论的实测异常

【实测】整张镜像里，**交换机服务代码区 0x0209BB00–0x0209E400 内只有 3 条 BL 指向镜像外**
（capstone 逐条精确反汇编扫描，不是朴素字扫描）：

```
0x0209C000  bl 0x010026D8   ← B.2 的「读开关状态」调用本身
0x0209C910  bl 0x01002784
0x0209C920  bl 0x010033BC
```

【实测】全镜像有 1,471 条 BL 指向 0x0100xxxx 页，所以这不是交换机独有的怪癖，
而是**整份固件对「0x01000000 那个模块」的普遍依赖**——而该模块 **不在 p0_image.bin 里**。
【推断】0x01000000 处有另一块代码（第二段固件 / 上电拷入的模块）。
【未知】它是真实硬件上的第二段 flash，还是被拷贝到 0x01000000 的 RAM 代码；
这直接决定「交换机服务在本机型能不能用」。**建议母代理优先核实**：
若 K-3 II 固件其实是两段（0x01000000 段 + 0x02000000 段），
那么按键驱动真正碰硬件的那一层很可能在被漏掉的那段里。

---

## C. 动态采样点普查

### C.1 交换机 / UI 代码：一次都没执行

【实测】在代码区装 Unicorn 精确区间钩子，分别跑到 20,000,000 与 1,200,000,000 条：

| 区间 | 20M 执行数 | 1.2e9 执行数 |
|---|---|---|
| 0x0209BB00–0x0209E400（CSwitchService / CMatrixSwitchService / Factory 全部代码） | **0** | **0** |
| 0x02074D00–0x02075000（CSwitchInformationService / 通知链） | 0 | 0 |
| 0x0247D000–0x0247D900（CSwitchTestMode / HandleSwitchDown） | 0 | 0 |
| 0x020A8A00–0x020A9300（COperationButton / COperationDial） | 0 | 0 |
| 0x028209C0–0x02821000（SRIC 驱动主体） | 1037 | **200**（= 单趟初始化） |

1.2e9 那次：ins=1.2e9、wfi=11920、timer tick=11999、IRQ=6038、SVC=23719、
控制台仍然只有 Root\r\n。设备读总数 4,421,942（绝大多数是 DRAM）。
→ 【实测】**按键/开关这一层整体休眠，模拟器根本没走到创建它的那一步。**

### C.2 全设备读地址普查（20M）

只有下列外设出现**重复**访问（其余都是一次性初始化）：

| 地址 | 次数 | 设备 | 读它的 PC | 性质（实测） |
|---|---|---|---|---|
| 0xD0002020 | 7055 | gpio | **0x02703B88 / 0x02703BB4** | **不是读，是 RMW 写**（orr/bic 后写回），来自 GpioPin 助手 |
| 0x30013000 | 892 | codecbus | 0x02754DF4 / 0x02754F90 / 0x02754FDC | 忙等状态字（值 0x01/0x11/0x31） |
| 0x30013004 | 666 | codecbus | 0x027550E8 / 0x027550F8 / 0x027550C8 | 同上 |
| 0x3001301C | 148 | codecbus | 0x02754F00 / 0x02754F14 | 同上 |
| 0xD0002120 | 119 | gpio | 0x02703C7C | 同 1，RMW 写；统一由驱动助手 0x02131508 发起 |
| 0x30070000 / 0x30070100 / 0x30070300 | 27 | SRIC | 0x02820AB8…0x02820D78 | 只有上电一趟握手 |

【实测】GpioPin 类（0x02703B40–0x02703D20）语义已还原：
+0x10 = 数据寄存器指针，+0x14 = 方向/输出使能寄存器指针，+0x18 = 第三寄存器，
+0x24 = 位掩码；方法 = set2(0x02703B40) / clear(0x02703B78) / set(0x02703BA4) /
readBitInv(0x02703BD0) / readBit(0x02703BEC) / set3(0x02703C04) / clear2(0x02703C40) / set4(0x02703C6C)…

**决定性实测：整个 20M 里 readBit 只被调用 1 次、readBitInv 只被调用 1 次。**
即 **上电阶段根本没有 GPIO 输入采样**；7000 次 GPIO 操作全是输出翻转。

【实测】这些翻转来自位带软件串口 0x0271D95C（8/16 位、LSB 先出，
时钟位 0x04、数据位 0x08，都在 0xD0002020）；它有一个「读使能」标志 [obj+0x1c]，
本机型上电期间该标志为 0 ⇒ **这条串口是单向只写**，不可能是按键输入通道。
另一个引脚（0xD0002020 bit5）也在同一循环里翻转。

【推断】上电阶段唯一的周期性外设活动是：(1) 单向位带串口输出、(2) codec 总线忙等、
(3) SRIC 一次性握手。**没有任何「周期采样输入」的外设**——这正是
「按键采样代码还没起来」的镜像。

---

## D. 改值实验

方法：UC_HOOK_CODE 在**目标 ldr 指令处**触发（Unicorn 的 CODE 钩子在指令执行前触发），
在钩子里把该指令要读的 MMIO 字改成注入值，于是固件自己的 ldr 读到我们给的数。
指纹 = 控制台 + WFI 次数 + timer tick + SVC/IRQ 计数 + 每地址设备读计数 MD5 + 设备写日志 MD5。
脚本：`_analysis/s1_flip.py`（6M）/`s1_flip2.py`（20M）。

| 模式 | 注入位置（PC → 地址=值） | 实际注入次数 | 指纹是否分叉 |
|---|---|---|---|
| base | — | 0 | 基准：wfi=127 ticks=199 irqs=135 svc=18368，reads_md5=02a9f303cd9a8287，writelog_md5=2dd47691c33a8bbd |
| codec | 9 个读 0x30013000/0x30013004 的 PC → 全注入 0x31 | **1557** | **否**（reads_md5 / writelog_md5 / 全部计数逐位相同） |
| gpio | 0x02703B88、0x02703BB4 → 0xD0002020=0xFFFF | **7078** | **否**（只有写日志 MD5 变：RMW 把注入值写回；PC/计数不变） |
| sric | 12 个 SRIC 读 PC → 0x30070000/0x30070100/0x30070300 注入 0xFFFFFFFF/0 | 12 | **否**（同上，只有写日志变） |

【实测】结论：**当前可达的全部外设候选点，改值都不能让固件 PC 轨迹分叉**。
固件从上电到 idle 走的是固定剧本，不读任何输入。

【实测】20M 时 SRIC 的 27 次读全部是「写什么读回什么」的自读改写；
即使把读值全改成 0xFFFFFFFF，控制台/分支也没变（没有出现「握手成功」的另一条路径
⇒ 判定握手的那一位不在这些读地址里）。

---

## E. 结论

### E.1 判定

| 项 | 结果 |
|---|---|
| A 类名表结构 | **成功**（格式/边界/RTTI 链全部确定，见 §A） |
| B 对象与 vtable 与采样链 | **成功**（精确到指令：0x0209C02C → 0x0209BFE8 → bl 0x010026D8） |
| C 动态普查 | **成功**（结论：交换机层 0 次执行，无输入采样） |
| **D 改值 → PC 分叉** | **失败**：采样指令所在代码 1.2e9 条内 0 次执行；可达外设改值全部零影响 |

按任务书判定标准，本轮定位 **不能算「定位成功」**，只能算
「**静态定位完成 + 动态不可达已证伪**」。

### E.2 为什么必然失败（因果，不是借口）

1. 采样点 0x0209C000 位于 CMatrixSwitchService::poll 内，而 poll 只在
   CSwitchServiceFactory::create()（0x0209BC9C）造出对象、并由应用层周期调用之后才跑。
2. 该工厂的 20 个使用点（0x02036344、0x0203DDE4、0x02073304、0x0207BDB0、
   0x0208949C、0x0208E310、0x0209C34C、0x020A8B5C…）全在 **UI/操作类**里，
   而这些类（含 COperationButton 0x020A8B34、COperationDial 0x020A9130、
   CSwitchTestMode 0x0247D4xx）在 1.2e9 条内也是 0 次执行。
3. 系统在 3,539,094 条进入内核 idle；控制台永远停在 Root，
   即 **应用层（MainApplication/UI）从未启动**——这是本项目已知「成像前端阻塞」的上游后果。

### E.3 下一步建议（按性价比排序）

1. **先核实 0x01000000 模块是否存在（最高优先）**：全镜像 1471 条 BL 指向该页，
   而本镜像不含它。若 K-3 II 固件是两段（0x01000000 + 0x02000000），
   那么「按键驱动真正访问硬件的那一层」很可能在缺失段里，
   §B.3 的 3 条 bl 0x0100xxxx 就是它的入口。做法：解原始固件（GXUP0004.DAT）
   看是否有第二段 16 MB，并反汇编该段 0x010026D8 / 0x01002784 / 0x010033BC。
2. 若确认单段：把精力放回「让应用层起来」，而不是继续找按键读点。
   判据：**0x0209BC54（工厂单例）被打过一次**，即说明应用层到了创建交换机服务那一步；
   只在 0x0209BC54 装一条指令的钩子做探针，成本极低。
3. 若只想做「按键注入」的最小可行路径（不改固件、不启动 UI）：
   手工造对象（DRAM 里 0x2C 字节，[+0x28]=0x020BE3F0，其余清零）；
   在 0x01000000 映射一页写桩（ldr r0,[pc,#0]; bx lr; .word <mask>）；
   调 0x0209C02C(obj) 采样，再用 0x0209C0FC/0x0209C140/0x0209C184 读按下/抬起/变化。
   这只能证明数据通路，**不能**让固件 PC 分叉（因为没有消费者在跑），不满足判定标准。
4. 若一定要满足「改值→PC 分叉」，必须先有一个**会读开关状态的消费者**在跑；
   当前镜像里一个都没有，因此该判据在现有可达状态下**不可满足**。

---

## F. 证据索引与未解项

### F.1 脚本与产物（全部可复现）

| 脚本 | 作用 |
|---|---|
| s1_nametab.py | 解析 0x020D1074 起的 <len><name> 名字簇 |
| s1_types.py | 名字 → _ZTS 引用点 → _ZTI → vtable 链 |
| s1_vt.py | 枚举 251 个 typeinfo / 223 组 vtable，可正则过滤类名 |
| s1_dump.py | 区间字转储 + 指针归类 |
| s1_dis.py / s1_dis2.py / s1_dis3.py | ARM 反汇编（s1_dis3 可在未定义字处重新同步） |
| s1_xref.py | 全镜像 BL 调用表 + 字引用表（缓存 s1_callmap.json） |
| s1_dyn2.py | 区间代码覆盖 + 设备读普查 |
| s1_dyn3.py | 把设备读归因到 PC（(pc,addr) 计数 + 取值集合） |
| s1_dyn5.py | GpioPin 对象访问普查（方法/LR/寄存器/掩码） |
| s1_dyn6.py | 1.2e9 长跑可达性验证 |
| s1_dyn7.py | 0xD0002100 GPIO 组读点归因（LR/对象/值） |
| s1_flip.py / s1_flip2.py | 改值实验（6M / 20M + 强指纹） |
| s1_tab.py | 开关号 → (组,掩码) 表转储 |
| s1_offbl.py | 全镜像精确扫描「BL 目标在镜像外」 |

文本产物：s1_matsvc.dis.txt、s1_csvc.dis.txt、s1_scan.dis.txt、s1_sric.dis.txt、
s1_gpio.dis.txt、s1_gpio2.dis.txt、s1_bb2.dis.txt、s1_swall.dis.txt、
s1_dyn2.txt、s1_dyn3.txt、s1_dyn5.txt、s1_dyn6.txt、s1_dyn7.txt、s1_flip2.txt。

### F.2 未解项（如实列出）

【未知】1. 0x010026D8 / 0x01002784 / 0x010033BC 三个函数的实现（不在本镜像）。
【未知】2. 注册表 id 0x31 / 0x32 / 0x33（三个「组选择」驱动）与 0x138（状态读取驱动）
         分别对应哪个类。注册入口 0x02026AA4(obj,id) 只有 15 个调用点，但 id 来自
         各工厂 classId 的返回值（不是立即数），本轮未逐个追。
【未知】3. ISwitch 第 3 槽（0x020B9F88）的语义。
【未知】4. 「组」与物理开关矩阵的对应关系（poll 只跑组 0/1/2 = 24 位，表里却有 11 个组）。
【未知】5. SRIC（0x30070000）到底是不是按键/开关的外设 IC。本文只证明它在上电里只做
         一次性握手、且改值不改变分支；**没有任何证据**把它和开关位图关联起来。
【推断】6. 0x01000000 是缺失的第二段代码（依据：1471 条跨段 BL + 该页无任何数据引用）。

---

# 附：呈现对象族身份（s1b_* 追加任务）

对象：vtable base = 0x02A730F8、第二 = 0x02A73120（第三 = 0x02A73134，见下）；对象大小 **0x148**。
结论一句话：**这个类没有 RTTI（typeinfo 槽 = 0），所以「类名」在镜像里不存在**；
但它所在子系统、创建者、控制原语、以及「为什么永远不跑」都已查清。

## A. 类名：不可得（不是没查到，是不存在）

【实测】三个 vtable 组的组头（组头 = 第一个函数槽前两个字）：

| 组头地址 | offset-to-top | typeinfo |
|---|---|---|
| 0x02A730F0 / 0x02A730F4 | 0x00000000 | **0x00000000** |
| 0x02A73118 / 0x02A7311C | 0xFFFFFFFC (−4) | **0x00000000** |
| 0x02A7312C / 0x02A73130 | 0xFFFFFFF8 (−8) | **0x00000000** |

⇒ 三个基类子对象分别在 +0 / +4 / +8，**typeinfo 全部为空**（该编译单元没开 RTTI）。

三条独立旁证：

1. 【实测】全镜像 RTTI 普查（`_analysis/s1b_vt2.py`）：共 **281 个 typeinfo 对象，全部落在
   0x020D0000–0x020D5FFF**；**没有任何** typeinfo 的引用点落在 0x02A00000–0x02B00000。
2. 【实测】同一模块 15 个兄弟子系统的构造器所装 vtable，其 typeinfo 槽**全是 0**：
   0x0251779C→0x02A687C0、0x0251A118→0x02A5D0FC、0x02517910→0x02A6DD60、
   0x02547D34→0x02A6D918、0x027A029C→0x02A5A9CC、0x0279D3CC→0x02A59E3C、
   0x02795EDC→0x02A61A40、**0x02714B74→0x02A730F8**、0x02751F30→0x02A68A78、
   0x02661D38→0x02A5EAE4、0x025672F0→0x02A6E088、0x02718610→0x02A68474、
   0x02540520→0x02A5D908、0x02535D98→0x02A7471C、0x02540A70→0x02A70F60。
3. 【实测】全镜像只有 24 个类留下过 `Class::func` 形式的调试串（都在驱动/成像层，
   例如 CColorInterpolationDriver::DumpYCbCrOperation），**本模块一个都没有**。

⇒ 类名只能按**行为**命名。实测行为是：**帧提交 + 呈现泵（presentation pump）**。

## B. 谁创建它

【实测】构造器 **0x02714B74**（不是 0x02714BDC，见 §C）在镜像里**只有 1 个静态调用者：
0x024F1894**，位于函数 **0x024F1790** 内。

0x024F1790 是「owner 类」的一个 vtable 槽：
* owner vtable 组头 **0x02A754A4**（offset-to-top 0，typeinfo 同样 = 0），函数槽
  0x02A754AC=0x024F16D4(dtor) / 0x02A754B0=0x024F21A0 / **0x02A754B4=0x024F1790** /
  0x02A754B8=0x024F1B0C / 0x02A754BC=0x024F1CD4 / 0x02A754C0=0x024F2104。
* 0x024F1790 用 `operator new`（0x02712828）连续创建 **16 个子系统对象**，逐个存进 owner 字段：

```
[+0x20] size 0x1C    ctor 0x0251779C
[+0x04] size 0x58    ctor 0x0251A118
[+0x08] size 0xCC    ctor 0x02517910
[+0x0C] size 0x68    ctor 0x02547D34
[+0x1C] size 0x2188  ctor 0x027A029C   (大对象)
[+0x28] size 0x110   ctor 0x0279D3CC
[+0x24] size 0x49C8  ctor 0x02795EDC   (大对象)
[+0x2C] size 0x148   ctor 0x02714B74   <<< 本文的对象（呈现泵）
[+0x30] size 0x100   ctor 0x02751F30
[+0x14] size 0xD388  ctor 0x02661D38   (大对象)
[+0x38] size 0xC0C   ctor 0x025672F0
[+0x3C] size 0xCD50  ctor 0x02718610   (大对象)
[+0x34] size 0x8CF0  ctor 0x02624254   (大对象)
[+0x4C] size 0x24    ctor 0x02540520
[+0x40] size 0xA00   ctor 0x02535D98
[+0x44] size 0x64    ctor 0x02540A70
```

【实测】运行期访问点：**0x0266xxxx 模块**从一个大上下文对象的 **+0x9758** 取本对象指针
（`movw r0,#0x9758 ; ldr r0,[r4,r0]`），并直接调用它的 3 个**非虚**方法：

| 方法 | 调用点 | 语义（实测） |
|---|---|---|
| 0x02714F18 | 0x026671A4 | 暂停：signal flag 2 → 等 flag 1 |
| 0x02714F54 | 0x02665840 | 停止/关闭：signal flag 4、提层 0x02795748、释放 0x02795324、0x0272AE9C、置 [+0x44]=1、再等 flag 4 |
| 0x02714E24 | 0x02666E1C | 配置：填 0x1C 字节描述符（0x0281D0xx 一族 setter，含 0x280/0x168），调 0x0272ABFC |

【实测】**静态可达性为 0**：
* owner 的 6 个方法**都没有 BL 调用者**，只有 vtable 里的自引用
  （0x024F16D4 仅被 0x024F21A0 内的 0x024F21A4 调用，即 deleting-dtor 调 dtor）。
* owner 的单例取用 **0x024F1780**（`ldr r0,[pc]; bl 0x027126EC; ldr r0,[pc];`）在镜像里
  **既无 BL 调用者，也无任何字面量引用**。
⇒ 【推断】本子系统在本镜像的启动路径上根本没有入口；这与派单方实测的「0 命中」完全一致，
所以它**不可能**靠「补外设值」被激活——必须先有人创建 owner。

【实测】基类 vtable：0x02A77354（由 0x0270BF4C 安装，见 §D 的同步对象基类）、
0x02A611CC（由 0x0270C2D0 安装）；成员 +0x24 的 vtable 0x02A58320（由 0x0270C2F4 安装）。

## C. 0x02712844 是什么（对上一条事实的纠正）

* 【实测】**0x02712844 = `operator delete`**：
  ```push {r4,lr}; movs r4,r0; popeq {r4,pc}; bl 0x026EFC28; mov r1,r4; pop {r4,lr}; b 0x026EFCE4```
  配套的 `operator new` = **0x02712828**（`push; mov r4,r0; bl 0x026EFC28; mov r1,r4; mov r2,#1; b 0x026EFC64`）。
* 所以 **0x02714C1C = deleting destructor（D0）**：`bl 0x02714BDC(dtor D1) ; b 0x02712844(delete)`，
  **不是 new/注册入口**。
* 【纠正】交接里「0x02714BDC = 构造器」应改为 **析构器 D1**（它先装 vtable 再拆成员：
  0x0270C308 / 0x0270BF68 / 0x0270C2DC / 0x02702BA0）。**真正的构造器是 0x02714B74**：
  ```
  bl 0x02702B94 ; add r0,#4 ; bl 0x0270C2D0        ; 基类 ctor（装 0x02A611CC）
  add r0,#4     ; bl 0x0270BF4C                     ; 基类 ctor（装 0x02A77354，同步对象）
  ldr r1,=0x02A730F8 ; str r1,[r0]
  add r1,#0x28       ; str r1,[r0,#4]                ; 0x02A73120
  add r1,#0x14       ; str r1,[r0,#8]                ; 0x02A73134
  [+0x18]/[+0x1C]/[+0x20] = 0
  bl 0x0270C2F4      ; 成员 ctor @+0x24（同步对象封装，vtable 0x02A58320）
  bl 0x0281D058      ; 成员 @+0x2C 起；[+0x44] = 0
  bl 0x0281B9F4      ; 成员 @+0x48
  ```
* 结论：**没有「经由 0x02714C1C 的创建路径」**；它只可能作为 vtable 槽被调用。

## D. 0x0270C408 / 0x0270C3E8 / 0x0270C3CC 是什么

【实测】它们是 **OS 同步对象封装类**的成员函数族（对象结构：vtable @ +0，系统实体 id @ +4；
vtable 由 0x0270BF4C 安装 = 0x02A77354）：

| 函数 | 实现 | 语义（实测） |
|---|---|---|
| 0x0270C034(obj,a,b) | → 0x0270BF7C → `bl 0x024ACFB8` | **创建**（0x34 字节创建包压栈），id 存 [obj+4]，错误码映射 −0/−1/−2 |
| 0x0270C384(obj,a) | → 0x0270C31C → `bl 0x024AD000` | **创建**（变体） |
| 0x0270C408(obj,mask,&out,tmo) | `ldr r0,[obj+4]; bl 0x027B1638` | **带超时等待**（5 参数全透传） |
| 0x0270C3E8(obj,bits) | `mvn r1,r1; ldr r0,[obj+4]; bl 0x027DB328` | **置/清位（信号）** |
| 0x0270C3CC(obj) | `ldr r0,[obj+4]; bl 0x027B1610` | 另一个**等待/检查**，返回 1=成功 |

底层三个目标 0x027B1610 / 0x027B1638 / 0x027DB328 都是**系统调用包装**：
把参数压栈后统一 `bl 0x02544CB4`，系统调用号从各自的字面量池取（r1 = [pc,#]）——
【推断】即 T-Kernel 系的 tk_cre_*/tk_wai_*/tk_sig_* 包装，0x02544CB4 是 svc 蹦床。

【实测】于是 0x02714DB0 的循环语义完全确定（事件标志驱动的呈现泵）：

```
r6 = &全局 0x02A5461C              ; 超时值
L:  wait(this+0x24, bit1, &, *r6)   ; 0x0270C408
    signal(this+0x24, ~bit1)        ; 0x0270C3E8
    [this+0x44] = 0
    bl 0x02714D8C                   ; ★ 提层：0x0279554C → 0x024B70D4 → 0x024F3C20(0x20800xxx)
    wait/destroy(this+0x24, 2)      ; 0x0270C3CC
L2: bl 0x02714C5C                   ; 一帧更新（时间比较 0x0272ACC0 / 0x0272D8BC 等）
    if [this+0x44] != 0 { [this+0x44]=0 ; goto L2 }   ; 「立刻再跑一帧」
    else { wait/destroy(this+0x24,4) ; goto L }
```

【实测】**关键常量：全局 0x02A5461C = 0xFFFFFFFF**（TMO_FEVR / 无限等待）。
⇒ 这个泵一旦启动就会**永久阻塞在 flag bit1 上**，除非有其它模块 signal 它。
配合 §B 的「无静态入口」可以确定：**在现有模拟器可达状态下，它连启动都不会发生**。

## E. 新增脚本

| 脚本 | 作用 |
|---|---|
| s1b_pres.py | 0x02A730F8 vtable 组扫描 + 引用统计 |
| s1b_names.py | 全镜像 `<len><name>` 名字簇扫描（共 24 个簇） |
| s1b_vt2.py | 全镜像 RTTI 普查（281 个 typeinfo 及其引用点） |
| s1b_cls.py | 从运行期字符串里收类名（`Class::func`） |
| s1b_reach.py | 静态可达性 + 兄弟子系统 ctor→vtable→typeinfo 检查 |
| s1b_owner.py / s1b_own2.py | owner vtable 解析与字面量引用 |
| s1b_lit.py | 代码段里 PC 相对 LDR 的字符串字面量提取（本例为空） |
| s1b_who.py | 关键函数 BL 调用者/字面量引用批量查询 |
