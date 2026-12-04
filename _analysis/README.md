# _analysis 工具索引（PENTAX K-3 II 固件模拟器）

本目录下的分析工具全部可复现，不修改固件、不修改 k3ii/。
生成时间：2026-11-30 06:40（本机时间）

## 一、模拟器核心（k3ii/，85 个测试 + 24 项基线）

| 命令 | 用途 |
|---|---|
| `py -m pytest -q` | 85 个单元测试 |
| `py _analysis/verify_all.py` | 24 项基线检查 |

基线：指令数 3,539,094、设备数 37、未建模访问 0、固件补丁 0。

## 二、驱动实时取景（LV）

| 工具 | 用途 |
|---|---|
| `lv_full.py` | 一键驱动 LV：假虚表 + 内核信号 + 外设供位 |
| `signal_lv.py` | 用内核原语 0x0213F0C8 给对象发信号 |
| `gt1_fakevt.py` | 给 LVS 装假虚表的原始实验 |
| `gw1_firstdev.py` | 抓 LV 第一次访问外设 |
| `ha1_lastpoll.py` | 抓阻塞前的最后轮询 |
| `gv1_where.py` | 看 LV 跑到哪些代码页 |

当前结果：读 350 个成像寄存器、申请图像缓冲、8 次帧缓冲写，然后等待。

## 三、界面资源

| 工具 | 产物 |
|---|---|
| `decode_ui.py` | `ui_strings_all.txt`（14 语种 6,342 条） |
| `font_dump.py` | `font_dump.json`（103 个字形原始数据） |
| `font_decode.py` | 字形命令流解码器（14 条命令） |
| `text_render.py` | 用固件字库渲染任意文本 |
| `font_specimen.py` | `font_specimen.png`（完整字库样本表） |
| `mockui.py` | `mockui.png`（合成界面） |

字库：偏移表 0x029E1170、数据 0x029E1314、103 字形、
每行 6 字节 = 24 像素、每字节 4 个 2bpp 像素、字符步进 24。

## 四、屏幕与显示

| 工具 | 用途 |
|---|---|
| `screen.py` | 把帧缓冲 0x20A00000 渲染成 PNG |
| `gen_regmap.py` | `imaging_regmap.md`（662 个成像寄存器地图） |

## 五、关键地址速查

| 项 | 地址 |
|---|---|
| 镜像基址 / 入口 | 0x02000000 / 0x02000200 |
| TC 表 | 0x409F8008，步长 0xF0 |
| LV 任务 | 槽 68，TCB 0x409FBFC8，main 0x026743B0 |
| LV 同步对象 | 0x40A02B28 |
| 等待对象结构 | +0x00 链头 / +0x04 链尾 / +0x10 属性 |
| 内核唤醒原语 | 0x0213F068 / 0x0213F0C8 / 0x0213EBA4 |
| 通用任务入口桩 | 0x0270C1DC |
| 文本绘制入口 | 0x0269F430 → 0x0282AC54 |
| 字形绘制 | 0x0282A940 |
| 字库偏移表 / 数据 | 0x029E1170 / 0x029E1314 |
| 语种索引表 | 0x02E4B000 |
| 显示控制器 | 0x20800000–0x2082FFFF |
| 层描述表 | 0x404A7900（4 项 × 0x20） |
| 帧缓冲 | 0x20A00000，512x368x4 |
| IRQ 分派链 | 0x02000018 → 0x02000048 → 0x022EC29C → 0x4030832C |
| 每 IRQ 注册表 | [0x40308118] = 0x409F2808，项宽 0x40 |

## 六、唯一阻塞点

**成像前端硬件模型**。范围：

* 位域访问器一族 `0x024E4D70–0x024E4E80`；
* 同步对象 `0x40A02B28`（全系统无生产者）；
* 中断注册表（除定时器外几乎无真实处理函数）。

已排除的路径（全部实测无效）：

* 27 个中断编号逐个触发；
* 14 个寄存器 6 种读值时序；
* 手工填层描述表；
* 多轮信号（6 轮 x 2000 万条）。
## 七、2026-12-01 凌晨新增（攻坚轮）

### 7.1 修复版 LV 驱动

| 工具 | 说明 |
|---|---|
| **lv_full2.py** | 补了 [LVS+8]/[LVS+4]/[LVS+0x0C] 四张假虚表，外设供位改 0xFFFFFFFC。相对 lv_full：成像寄存器 350→636、帧缓冲写 8→19,996、帧缓冲内容变化。**推荐用它替代 lv_full** |
| rev54_imgmodel.py | lv_full2 + 成像忙位瞬时完成补丁 |

### 7.2 显示链路与呈现泵

| 工具 | 说明 |
|---|---|
| rev40_present.py / rev41_present2.py | 唤醒呈现任务（槽66）并观察显示控制器写 |
| rev44_screen.py | 唤醒槽66 + 导出帧缓冲 PNG |
| rev45_comb.py | LV + 呈现任务同时驱动 |
| rev57_disptask.py | 唤醒显示驱动任务（槽20/24） |
| rev63_pump.py | 通用任务泵：对多个任务的等待对象用固件事件 API 置位 |
| rev64_hal.py | 把缺失的 0x01000000 段映射成零页做实验 |

### 7.3 反向追踪工具

| 工具 | 说明 |
|---|---|
| rev14_callers.py / rev16_chain.py / rev17_up.py | BL 调用者向上追链 |
| rev23_vtscan.py / rev24_vtdump.py / rev32_classref.py | vtable 扫描与 dump |
| rev55_drvinit.py | 动态找某个全局的写入者 |
| rev56_taskreg.py / rev39_tasks2.py | 89 个任务按 main 分区 |
| rev65_imgpoll.py | 启动期成像块读点普查 |

### 7.4 本轮新增的关键地址

| 项 | 地址 |
|---|---|
| 呈现泵任务 | **槽 66**，TCB 0x409FBDE8，main 0x02714E1C，等待事件句柄 0x6A @ 0x40A02528 |
| 呈现泵 vtable | 0x02A730F8（base）/ 0x02A73120 / 0x02A73134 |
| 呈现泵构造/析构 | 构造 0x02714B74、析构D1 0x02714BDC、删除型析构D0 0x02714C1C |
| 呈现循环 | 0x02714DB0（vtable base+0x18 槽） |
| 图层提交链 | 0x02714D8C → 0x0279554C → 0x024B70D4 → 0x024F3C20 |
| 显示驱动全局 | **0x4041E878**（+0x04 是同步对象指针，启动后为 0xFFFFFFFF 未初始化） |
| 层描述符数组 | 0x404A7820（呈现泵实际用的）；0x404A7900 是另一张 |
| 显示驱动任务 | 槽 20（main 0x024D5B9C）、槽 24（main 0x024ECC20） |
| 内核对象表 | **0x40A01808**，容量 210，步长 0x20，句柄 = (addr-0x40A01808)/0x20+1 |
| 事件发送 API | **0x0212A7DC**，参数块 {+0x00 句柄, +0x04 位图} |
| 内核同步对象构造 | 0x0270BF4C（装 vtable 0x02A77354）、0x0270C034（创建） |
| 显示控制器触发位 | 0x20800500 的 bit 0x200（pc=0x024F409C 写） |

### 7.5 本轮登记的新未知

| # | 未知 |
|---|---|
| 1 | **0x01000000 段**：1,220 条 BL 指向它，但镜像与内存映射都没有 |
| 2 | 显示驱动全局 0x4041E878 的真实初始化者（owner 初始化 0x024F1790 会挂住） |
| 3 | 按键真实读取点（已排除 SIO 通道 2 / DPU 串行口） |
| 4 | 呈现泵取帧等待的同步对象应由谁 post |
## 八、包内可复用组件（2026-12-01 新增，均已测试）

| 模块 | 用途 | 测试 |
|---|---|---|
| `k3ii/host/probe.py` | 宿主侧探针：调固件函数、置事件、读写 TCB | tests/test_host_probe.py 7 条 |
| `k3ii/host/lvdrive.py` | `Supply` 外设供位组件（假硬件，带防呆） | tests/test_supply.py 4 条 |
| `k3ii/devices/imaging.py` | 成像前端最小模型（真影子 + 忙位瞬时完成） | tests/test_imaging_frontend.py 5 条 |
| `k3ii/devices/usio.py` | 串口（TX 控制台 + RX 回环） | tests/test_usio_rx.py 6 条 |
| `k3ii/cli/hoststate.py` | 打印任务/同步状态 | tests/test_cli.py 4 条 |
| `k3ii/cli/display.py` | 打印显示通路五环状态 | tests/test_cli.py 4 条 |

### 两条诊断命令

    py -m k3ii.cli.hoststate            # 任务槽、状态分布、被等待最多的同步对象
    py -m k3ii.cli.display --png fb.png # 显示五环 + 导出帧缓冲

## 九、本轮排除的两个方向

| # | 块 | 结论 |
|---|---|---|
| 1 | HDMI 0x30018000 | **热插拔去抖**：+0x09 bit1 每 1000 万条指令轮询一次，与目标无关 |
| 2 | SRIC 0x30070000 | **只被配置、不被采样**：27 次访问全是读-改-写成对，无轮询 |

## 十、一个失败的重构（留档）

`k3ii/host/lvdrive.drive()` 想把 `_analysis/lv_full2.py` 搬进包里，
但**无法复现参考实现的效果**（参考：成像寄存器 636、帧缓冲写 19,996；重构版：0 / 0）。
已删除该重构，只保留其中独立成立且有测试的 `Supply` 组件。
**LV 驱动流程仍以 `_analysis/lv_full2.py` 为准。**
## 十一、LV 参考驱动的回归守卫

`_analysis/lv_full2.py` 是「LV 能跑多深」的唯一参考实现，但它自己没有断言。
本项目已经因为「假虚表漏一张」白跑过一整轮分析，所以加了守卫：

    py _analysis/verify_lv.py

它钉住 2026-12-01 的六项实测值：

| 项 | 期望 |
|---|---|
| stop | max-instructions |
| 成像寄存器被读 | 636 |
| 显示控制器写 | 0 |
| 层表写 | 0 |
| 帧缓冲写 | 19,996 |
| 主帧缓冲 SHA256[:16] | eeee82e0ddb2d01e |

任何一项变化都会报 FAIL，并打印原始输出。
## 十二、按键链路（2026-12-01 06:15 新增）

| 工具/模块 | 说明 |
|---|---|
| **k3ii/host/keypad.py** | 在缺失段 `0x01000000` 补 12 字节桩到 `0x010026D8`，驱动固件自己的按键采样 |
| tests/test_keypad.py | 7 条：桩位置、位图更新、首次全按下、松开检测、按住无事件、三组轮询、段常量 |
| _analysis/rev108_keystub.py | 最初的验证脚本（位图 0b101/0b100 的边沿检测） |
| _analysis/rev105_vtablemap3.py | 解析「类 → 函数表」注册表，247 条 |
| _analysis/rev94_classmap.py | 解析 RTTI 类名表，275 条 |

### 按键架构（实测）

    0x0209C02C  CMatrixSwitchService::poll     for group in 0..2
    0x0209BFE8  CMatrixSwitchService::sample   bl 0x010026D8（缺失段）
                +0x09 当前 / +0x0C 松开 / +0x0F 按下 / +0x12 变化

### 相关的类（来自类清册）

`CSwitchService`(0x020D317C)、`CMatrixSwitchService`(0x020D4074)、
`CSwitchServiceFactory`(0x020D4298)、`ISwitch`(0x020D4F1C)、
`COperationDial`(0x020D3090)、`CDisplayService`(0x020D3320)

---

## 九、2026-12-05 凌晨新增（自主推进那一夜）

> 完整背景见 `docs/PENTAX-K3II-自主推进记录-2026-12-05.md`（11.4 万字节，含结论台账）。
> 这一节只做「脚本 → 一句话用途」的索引，方便下次直接找到工具。

### 基础设施

| 工具 | 用途 |
|---|---|
| `profiles.py` | **四个标准运行轮廓**（P-cold / P-tick / P-irq / P-resume）。任何结论都要标明出自哪个 |
| `check_all.py` | **四项检查一键跑**（pytest + verify_all + verify_lv + consistency_check）；`--fast` 约 29 秒 |
| `task_classes.py` | 导出 **66 个任务类表** → `task_classes.md` / `.json`（vtable、槽、run 方法） |
| `u1_force_run.py` | **强制派发探针**：不经事件机制直接调任务类 run 方法，统计外设写 |

### 第二核（C-Core）曲线

| 工具 | 结论 |
|---|---|
| `c7_faults.py` | 关掉按需补零页 → 第一次未建模访问是 `0xCB000000`（约 5.2 万条） |
| `c9_cbmap.py` | `0xCB000000` 段只有 2 次读 + 2 次写（置 bit28/bit31） |
| `r3_callers.py` | 使能三连的调用链追到第 4 层 |
| `r8_entry.py` | 第一次进 DRAM 是异常返回 `subs pc,lr,#4`，`lr=0x40008120` |
| `r10_table.py` | A9 对 `0x40008000-0x40008FFF` **0 次写** |
| `t13_corewrites.py` | 第二核自己写 DRAM 91,494 次 / 54 页，并把它清零 |
| `t15_buckets.py` | **按 1MB 分桶的完整硬件块映射**（12 个区） |
| `t18_pagetable.py` | `0x40000000` 是 **4096 项恒等映射的一级页表** |
| `t20_who.py` / `t22_blxhits.py` | `0x40008120` 是**它自己的上下文结构体**；三个 blx 的 vtable 全合法 |
| `e10_complete.py` | 给 bit31 补「自动完成」语义 —— **无行为变化**（假设否决） |
| `t16_irqreads.py` | 第二核只读 5 次中断控制器，**从不轮询** |

### A9 / 应用层

| 工具 | 结论 |
|---|---|
| `t1_tcb40.py` | **89 个 TCB 里只有 5 个被真正派发过**（0/18/19/69/73） |
| `t2_slots.py` / `t7_tasktable.py` | TCB 全字段转储；槽 16/82 从未完成初始化 |
| `t4b_evbits.py` | 83 个等待对象的事件位图**只被清零，从未匹配等待掩码** |
| `tb_vtable.py` | `TCB+0x0C` → C++ 对象 → `vtable[2]` = run 方法 |
| `tc_dpuclass.py` / `td_reach.py` | **没有一个任务类直接或 4 层内触及 DPU 驱动** |
| `w2_workers.py` | 45 个工人任务的对象池由 `0x0212C71C` 一次性建出 |
| `w5_pool3.py` | `0xFFFB0000` 在内核区是**失败返回码**；内核初始化顺序表在 `0x02128194` |
| `w11` / `w12`（`wb_753c3c.py` / `w12_modedial.py`） | `0x02753C3C` 读 `0xD0002044` bit0–3（模式位，带缓存）；扫 0..15 对启动无影响 |
| `v1_batchctx.py` / `v2_after.py` | 批量启动发生在**内核初始化序列内部**；该序列经函数指针调用 |
| `v4_entry.py` | 初始化结尾尾调用 `0x02151978` = **上下文切换例程**（用 TPIDRURO 取当前 TCB） |

### 模拟器正确性排查（都是**排除**，但值得记）

| 工具 | 查了什么 | 结论 |
|---|---|---|
| `t24c_ldmuser.py` | `ldm sp,{lr}^`（User 寄存器加载） | unicorn 实现正确 |
| `v5c_tpidruro.py` | `mcr/mrc p15,0,rX,c13,c0,4`（TPIDRURO） | unicorn 实现正确 |
