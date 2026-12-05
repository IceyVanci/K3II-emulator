
---

## M5-E（2026-12-06 03:00–03:15）显示模块 init 首次跑通：DPU ID 寄存器（模型假设 H-DPU-3）

### E1 setmode 0x024F320C 返回 -5（= `mvn r0,#4`）【实测】
从 `0x024F32F0` 起：`ldr r0,[0x4041E878]; ldr r0,[r0]` → r0 = **0xFFFFFFFF**，再 `bl 0x24FAC64`（锁）；
锁失败即 `mvnne r0,#4` = -5。根因不是参数，是**模块状态块的两个句柄还是 -1**。

### E2 模块 init 0x024F3100：硬件 ID 检查【实测 + 建模】
```
024F3108  ldr r0,[0x024F3BAC]   ; = 0x2080060C
024F3110  sub r1,r0,#0xf8       ; r1 = 0x20800514
024F3114  str r6,[r0]           ; 往 0x2080060C 写 1
024F3118  ldr r0,[r1]           ; 读 0x20800514
024F311C  cmp r0,#0x20
024F3120  mvnne r0,#5           ; != 0x20 -> 返回 -6，**不创建**内核对象
024F3144  bl 0x24FAC50 ; str r0,[r5]      ; state+0x00 = 对象句柄 1
024F3164  bl 0x24FAC00 ; str r0,[r5,#4]   ; state+0x04 = 对象句柄 2
```
⇒ 这是个**纯硬件读写握手**：写 1 → 读 ID → 必须等于 0x20。仿真内核以前返回 0（影子），于是 init 直接 -6。

**建模（模型假设 H-DPU-3）**：`k3ii/devices/dpu.py` 增加 `IDENT_REGISTERS = {0x514: 0x20}`（只读、写被忽略），
并新增 `Device.refresh()` 钩子（快照恢复后重新落常数，因为客户机读走的是 unicorn 映射页、直读影子）。
基线安全：P-cold 全程对 0x20800000–0x2082FFFF 零访问（M5-A1 实测），`test_run_profiles.py` 仍过。

### E3 效果【实测】
| 场景 | init 返回 | state+0x00 / +0x04 |
|---|---|---|
| 不建模 ID | **-6**（0xFFFFFFFA） | FFFFFFFF / FFFFFFFF |
| 建模 ID=0x20 | **0** | **00000028 / 0000000A**（两个内核对象真的被创建了） |

⇒ **显示驱动模块第一次被成功初始化**（此前整场从未成功）。
但 setmode 仍返回 -5：它要拿锁，而 host 探针不在任务上下文里 —— 这一步只能由显示任务自己走。

### E4 结论
* 显示链现在缺的是**调用者**，不再缺硬件握手；
* 新里程碑：M5-I「模块 init 成功」✅；M5-II「setmode 成功」需任务上下文；M9「自然帧」仍缺帧生产者。
* 新增/改动：`k3ii/devices/dpu.py`（IDENT_REGISTERS + read/write 覆盖 + refresh）、
  `k3ii/bus/device.py`（refresh 钩子）、`k3ii/engine/snapshot.py`（恢复后调 refresh）、
  `tests/test_dpu.py`（逐字节一致测试按常数区排除 + 新增 H-DPU-3 假设测试）。
