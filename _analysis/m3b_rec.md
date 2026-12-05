

## M3-B：`intno=3` 的**现象特征**与「干净停机点」

### B1：补充校准（没找到新来源）

| 指令 | intno |
|---|---|
| `mcr p14`（不存在的协处理器） | 无 |
| `eret` / `cpsie i` / `clrex` | 无 |
| `ldrex` | 无（抛 `UC_ERR_MAP`） |

所以到目前为止，**能产生 intno 的只有：svc=2、bkpt=7、smc=13**。

### B2：`intno=3` 的现象是「**不执行、只重试**」

记录前 12 次非 SVC 事件：

```
intno=3  pc=0x0000003C  last_pc=0x0100F3A8
intno=3  pc=0x00000040  last_pc=0x0100F3A8
intno=3  pc=0x00000044  last_pc=0x0100F3A8
intno=3  pc=0x00000048  last_pc=0x0100F3A8   …… pc 每次 +4，last_pc 一直不动
```

**`last_pc` 卡在 `0x0100F3A8` 说明：一条指令都没再被执行**，
unicorn 在反复触发同一个内部事件、并把 PC 递增。也就是说：

> **这不是“异常投递错了”，而是“取指/解码卡住后 unicorn 在原地重试”。**

### B3：据此把「未知 intno」改成**主动停机**

```python
if intno != 2 and not getattr(self, "_unknown_intr_stop", False):
    self._unknown_intr_stop = intno
    self.unknown_intr = (intno, pc, last_pc)
    u.emu_stop()      # 不再让模拟器空转
    return True
```

**效果**：C-Core 在 **420,000 条**处**干净停下**，并留下完整现场：

```
reason=count  pc=0x0000003C  counts={2: 803, 3: 1}
unknown_intr = (3, 0x0000003C, last_pc=0x0100F3A8)
```

这比之前的「2000 万条空转但什么也没发生」是一个实质改进：**现在有一个可反复复现的停机点**。

### B4：暂停判断 —— 还有一处未解的矛盾

上一轮已证明：把 `emu_start(0x3C)` 单独拿来跑**是成功的**（能顺着 `bl` 走到 `0x020B4EC8`）。
但在这里它触发的是「不执行、只重试」。两者状态差异还没找到，**这是下一轮的起点**。

### 下一轮

| # | 动作 | 判据 |
|---|---|---|
| 1 | 在停机点**逐项对比**「自动停机那一刻的状态」与「我手工 emu_start(0x3C) 时的状态」：CPSR(T 位)、SP、映射权限、PC 对齐 | 找出差异项 |
| 2 | 特别验证 **Thumb 位**：若 CPSR.T 被置上，0x3C 处的取指就是 Thumb，行为会完全不同 | 用 CPSR 打印确认 |
| 3 | 若确认是 T 位问题，检查是什么把 T 位置上的（`bx`/`ldm pc^`/异常返回） | 定位到那条指令 |
