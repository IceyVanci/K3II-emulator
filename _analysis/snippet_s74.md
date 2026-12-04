
---

# §74 A-0：按键硬件层补全（按组位图 + GPIO 电平 + 真固件折叠）

**本轮完成。** 目标是把「按键硬件」这一层在模拟器里做实，让固件自己的代码去判读，
而不是我们在宿主侧假装结果。全部零补丁。

## 74.1 先说结论

| 项 | 状态 |
|---|---|
| 按组位图（三组互不串扰） | ✅ 实测，见 74.5 |
| GPIO 电平 → 状态位 的闭环（跑真固件 0x0209CC68） | ✅ 实测，见 74.5 |
| 资源 id → 数据地址/掩码 的**真实值** | ❌ 【未知】属 C-Core 运行期数据，归 B 线 |
| mode 0 / mode 1 折叠 | ⏸ 需要 CMatrixSwitchService、拨轮、DPU 等 C-Core 对象 |

## 74.2 新发现一：加载表 0x020D5258 = {fn, src, dst, size}

镜像 0x020D5258 起是一张 16 字节项的表，四个字段的语义由前两个「函数」定死：

```
02021540  memcpy(r0=src, r1=dst, r2=len)   ; ldm r0! / stm r1!
02021568  memset(r1=dst, 0, r2=len)        ; 源字段被忽略
```

已核对的项（【实测】静态 + 运行期交叉）：

| 项地址 | fn | src | dst | size | 含义 |
|---|---|---|---|---|---|
| 0x020D525C | memcpy 0x02021540 | 0x020D91DC | 0x00102800 | 0x894 | C-Core SRAM 数据 |
| 0x020D526C | memcpy | 0x020D9A70 | 0x00103094 | 0xF4 | |
| 0x020D527C | memcpy | 0x020D9B64 | 0x40004000 | 0x7B8 | |
| 0x020D528C | memcpy | 0x020DA31C | 0x40006000 | 0x944 | C-Core 运行期数据区 |
| **0x020D529C** | **memcpy** | **0x020DAC60** | **0x01002400** | **0xD898** | **C-Core 的 SRAM 代码** |
| 0x020D52AC | memcpy | 0x020D9B64 | 0x00103188 | 0x978 | |
| **0x020D52BC** | **memset** | — | **0x40006944** | **0xA484** | **资源登记表清零** |
| 0x020D52CC | memset | — | 0x40108000 | 0x29A0 | BSS |
| 0x020D52DC | memset | — | 0x4010A9A0 | 0x210 | BSS |

⇒ 0x01002400 与 0x40006944 都是**被清零/搬入的目标**，不是缺失的段。
⇒ 资源登记表在启动时被**清空**，所以 A9 侧读它永远是 0（74.4 复测确认）。

## 74.3 新发现二：0x010026D8 的真实内容

0x010026D8 落在 0x01002400 起 0xD898 字节内，偏移 0x2D8，
真实字节 = 镜像 0x020DAC60 + 0x2D8 = **0x020DAF38**。反汇编：

```
020DAF38  push {r4,r5,r6,lr}
020DAF3C  mov  r4, r1          ; 索引（调用点恒为 0）
020DAF40  mov  r5, r0          ; 基址 = 开关对象的 [this+0x24]
020DAF44  bl   0x020DAE24
020DAF48  mov  r0, r5
020DAF4C  bl   0x020E80B0
020DAF50  mov  r1, r4
020DAF54  mov  r0, r5
020DAF58  bl   0x020DAD40
020DAF60  bl   0x020DAF00      ; 算出一个字节
020DAF64  add  r4, r4, r5
020DAF68  strb r0, [r4, #0x7C] ; 写回 base+idx+0x7C
020DAF7C  ldrb r0, [r4, #0x7C] ; 再读出来返回
020DAF80  pop  {r4,r5,r6,pc}
```

⇒ 它不是「直接返回位图」，而是「选通 → 采样 → 缓存到 base+0x7C → 返回缓存」。
⇒ 我们补的桩在**返回值语义**上等价（调用点只要 r0 = 该组位图），但去掉了里面的
   选通时序与缓存副作用。这一点必须在文档里写明，不能当成「等价实现」。

## 74.4 新发现三：硬件资源的读法是 tst 掩码

资源对象（构造器 0x02028B44）字段与描述符的对应关系【实测】：

| 描述符 | 对象 | 含义 | 来源 getter |
|---|---|---|---|
| desc+0x00 | obj+0x10 | **数据寄存器地址** | 0x020B9DD0 |
| desc+0x14 | obj+0x24 | **掩码** | 0x020B9DE0 |
| desc+0x1C | obj+0x2C | 资源 id | 0x020B9DA8 |

读一个位（0x0202C88C）：

```
r1 = [[resobj+0x10]]      ; 读数据寄存器
r0 = [resobj+0x24]        ; 掩码
tst r0, r1
moveq r0, #1              ; 位 == 0 -> 返回 1
movne r0, #0              ; 位 == 1 -> 返回 0
```

CSwitchService 的两个快路径（【实测】反汇编）：

| mode | 入口 | 资源 | 目标位 | 语义 |
|---|---|---|---|---|
| 2 | 0x0209CC2C (=ldr r0,[r4,#0x80]) | 0x91 | byte5.bit7 | 位值直接写入该位 |
| 3 | 0x0209CC68 | 0x42 (S1) | byte5.bit4 | 同上 |

收尾：0x0209CC4C 是「strb r0,[r1,#5]」写状态，0x0209CC50 起向资源 0x13A 发 13 字节。
**探针停在 0x0209CC50**（UC_HOOK_CODE 在指令执行前回调，停在 strb 本身会导致状态根本没写
——本轮踩过这个坑）。

登记表 0x40006944 的复测：A9 侧调用 0x02026C00 得基址 0x40006944，整表读回全 0；
C-Core 跑到第一个 SVC（0x020B52A4）之前只做了它的 memset。**登记发生在更后面**，
所以「资源 0x42 的数据地址与掩码」目前拿不到 —— 这是 B 线任务，不是 A 线能补的。

镜像里唯一找到的完整资源描述符只有两处（id 0x106 / 0x107），数据地址 **0x30010434**，
由构建器 0x020B8930/38/48/50/68/70 逐字段写入栈上描述符。按键的那些不在这两处。

## 74.5 验收（_analysis/a0_accept.py，全部实测）

按组位图（模拟器代行组选通职责）：

```
组0 期望 0x15 -> current=0x15 press=0x15 returned=True
组1 期望 0x22 -> current=0x22 press=0x22 returned=True
组2 期望 0x90 -> current=0x90 press=0x90 returned=True
```

跑真固件 0x0209CC68（mode 3）与 0x0209CC2C（mode 2），掩码为探针任意值：

```
S1 电平=0 -> stopped=0x0209CC50 status[5]=0xEF bit4=0
S1 电平=1 -> stopped=0x0209CC50 status[5]=0xFF bit4=1
0x91 电平=0 -> stopped=0x0209CC50 status[5]=0x7F bit7=0
0x91 电平=1 -> stopped=0x0209CC50 status[5]=0xFF bit7=1
两位互不影响: (S1=1,0x91=0)->0x7F ; (S1=0,0x91=1)->0xEF
```

⇒ **A-0 的验收判据（「0x0209C720(obj,3) 之后 status[5].bit4 翻转」）成立**，
且翻转是**固件自己的代码**算出来的，不是宿主写进去的。

## 74.6 代码

k3ii/host/keypad.py（v2，约 11 KB）：

* set_buttons(mask, group=None) —— 按组设位图；group=None 三组同设（兼容旧用法）
* sample(group) / poll() —— 走真固件 0x0209BFE8 / 0x0209C02C
* bind_resource(rid, addr, mask) —— 造固件认的资源对象 {+0x10, +0x24}
* set_level(addr, mask, level) / set_resource(rid, level) —— GPIO 影子内存
* collapse(mode) —— 跑真固件快路径，返回 13 字节状态与目标位；mode 0/1 显式 NotImplementedError
* 补的两页：0x01000000（桩）与 0x30010000（GPIO 影子），**都不进板级设备表**，
  因此 37 设备 / 已映射区 / 严格基线五项不变（verify_all 24/24 复测通过）

测试：tests/test_keypad.py 从 7 项扩到 17 项，全绿；全仓 128 项通过。

## 74.7 对 A / B 两线的影响

1. **A 线的验收口径改为「两层都看」**：既看 IRQ 0xB0 是否被取，也看 GPIO 电平是否
   真的被 0x0202C88C 读到并落到 byte5 的位上。
2. **B-5 的判据已经有了可执行版本**：把真实 (addr, mask) 交给 bind_resource，
   collapse(2)/collapse(3) 就能直接对拍。
3. **A-0 无法独立于 B 完成「真实值」这一半** —— 实测已确认资源登记发生在 C-Core
   跳出等待之后的初始化里。这一点原计划估低了，现更正：A-0 拆成
   A-0a（机制，已完成）与 A-0b（真实描述符，依赖 B）。
