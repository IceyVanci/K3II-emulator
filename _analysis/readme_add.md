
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
