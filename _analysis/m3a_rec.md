

## M3-A：**intno 校准实验**（本轮最有价值的产出）

### A1：unicorn 在本环境里什么时候报 intno、报什么

| 触发情况 | `UC_HOOK_INTR` 的 intno | 备注 |
|---|---|---|
| `svc #0` / `svc #5` | **2** | 两者都是 2；PC 已越过 SVC（= 地址+4） |
| `bkpt` | **7** | |
| `smc` | **13** | |
| `udf`（未定义指令） | **不报** | 抛 `UC_ERR_INSN_INVALID`；装了 `INSN_INVALID` 钩子后也不报 intr |
| 跳到未映射地址（取指失败） | **不报** | 抛 `UC_ERR_FETCH_UNMAPPED`，或由 `MEM_UNMAPPED` 钩子处理 |
| 未映射读 / 写 | **不报** | 由 `MEM_UNMAPPED` 钩子处理 |

### A2：因此 `intno` **不是** ARM 异常向量号

| ARM 向量号 | 含义 | unicorn 实测 |
|---|---|---|
| 2 | SVC | ✅ 吻合 |
| 1 | Undef | ❌ 不报（走 UcError） |
| 3 | PrefetchAbort | ❌ 不报（走 UcError） |
| 4 | DataAbort | ❌ 不报（走 UcError） |
| — | — | bkpt→7、smc→13：这两个号在 ARM 向量表里分别是 FIQ 和保留 |

**结论：`intno` 是 unicorn 内部的异常索引，只有 `intno == 2` 被我们证实等于 SVC。**

### A3：代码已按此修正

```python
# 旧：if 0 <= intno <= 5: target = SVC_DISPATCH
# 新：
if intno == 2:
    target = SVC_DISPATCH
elif 6 <= intno <= 0x10:
    ...  # ITCM 跳转表
```

### A4：修正后的 C-Core 行为

| 配置 | 结果 |
|---|---|
| 修正前 | 分派器 → 0x3C → intno=3 → 分派器 的**自维持死循环**（2000 万条仍在转） |
| **修正后** | 跑到 **50 万条**时触发 **PC 护栏**（`pc=0x387FFC`），不再有那个循环 |

`intno` 计数：`{2: 803, 3: 262129}` —— 说明那 26 万次 `intno=3` 事件仍然存在，
但现在**不再被当成 SVC 投递**。

### A5：仍未解决 / 下一轮

| # | 待解问题 | 可能方向 |
|---|---|---|
| 1 | `intno=3` 到底是什么（26 万次） | 试 `mrc/mcr` 不存在的协处理器、`ldrd` 非对齐、Thumb `udf` 等，把表补全 |
| 2 | 为什么 PC 会跑到 `0x387FFC`（ITCM 之外） | 那是异常没有被正确投递后的直接后果；先解决 1 再看 |
| 3 | PC 护栏的允许区是否该包含 `0x00200000-0x00400000` | 若 C-Core 真会用这段，应调整 CODE_RANGES |

**方向明确：把「触发条件 → intno」表补全，才能正确投递异常；在此之前不再猜测。**
