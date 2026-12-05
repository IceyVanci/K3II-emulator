

## ⚠️ M2-Z：**重大更正** —— unicorn 的 `intno` 是 ARM 异常向量号，不是 SVC 立即数

### Z1：直接证据

钩住分派器入口 `0x020B4EC4`，记录 LR 与 LR 附近的字：

```
lr=0x020B4D84   [lr-4] = 0xEF000004   <-- ARM SVC #4
lr=0x020B4DB8   [lr-4] = 0xEF000003   <-- ARM SVC #3
lr=0x020B52A4   [lr-4] = 0xEF000009   <-- ARM SVC #9
```

`LR = pc` 的写法是对的：`[lr-4]` 正是 SVC 指令字。

但与此同时，`self.svc[...]` 里记录的键是 unicorn 给的 `intno` —— 它的取值是：

| intno | 含义 |
|---|---|
| 1 | Undef |
| **2** | **SVC 异常** |
| **3** | **PrefetchAbort** |
| 4 | DataAbort |
| 6 | IRQ |
| 7 | FIQ |

**所以此前所有「`svc #2` 803 次」「`svc #3` 320 万次」的解读都是错的：**

```
svc={2: 803}      实际是 803 次 SVC 异常
svc={3: 3263615}  实际是 326 万次 PrefetchAbort（不是 svc #3！）
```

### Z2：这条更正解释了为什么“修好 LR 之后还是不对”

`on_intr` 里原有的判断：

```python
if 0 <= intno <= 5:
    target = SVC_DISPATCH        # 把 Undef/SVC/PrefetchAbort/DataAbort 全当 SVC 投递
```

于是 **Undef、PrefetchAbort、DataAbort 全部被当成 SVC 处理**，
实测 C-Core 有 **320 万次 PrefetchAbort** 被这样静默吞掉 —— 它一直在执行无效代码，而模型替它“兜住”了。

### Z3：已实现按异常类型的投递（`svc_entry="exc"`）

```python
EXC_TABLE = {
    1: ("undef", 0x1B, 0x00003758, 4),
    2: ("svc",   0x13, SVC_DISPATCH, 0),
    3: ("pabt",  0x17, 0x00003764, 4),
    4: ("dabt",  0x17, 0x00003770, 8),
    6: ("irq",   0x12, 0x00003640, 4),
}
```

目标地址全部来自 C-Core 自己写的向量表（实测 `0x24->0x3758`、`0x2C->0x3764`、`0x30->0x3770`、`0x34->0x3640`）。

| 模式 | 100 万条 | 异常计数 |
|---|---|---|
| `lr_pc`（默认） | 无停止 | SVC 异常 803、**PrefetchAbort 96,949** |
| `exc` | 无停止 | SVC 异常 803、**PrefetchAbort 6,678,789** |

两者都不再进入 DRAM，但都**淹没在 PrefetchAbort 里**。

### Z4：第一次 PrefetchAbort 的位置（关键锚点）

```
lr_pc：第一次 PrefetchAbort 在 pc=0x0000003C，约 42.5 万条之后
```

**`PC = 0x3C`** —— C-Core 跳到了低端 64 KB 里的 `0x3C` 处。

这说明：

| 项 | 状态 |
|---|---|
| 旧的「42 万条跑进 DRAM」 | ✅ 已修好（LR 约定） |
| **新的卡点** | **约 42.5 万条时 PC 变成 `0x3C`，随后持续 PrefetchAbort** |
| 按键采样 `0x010026D8` | ❌ 仍未到达 |

### 下一轮

| # | 动作 | 判据 |
|---|---|---|
| 1 | **查清 PC 为什么会变成 `0x3C`**：在 `0x3C` 之前那几十条指令里看是哪条 `bx`/`mov pc`/`subs pc` 造成的 | 找到具体指令与寄存器来源 |
| 2 | `0x3C` 恰好等于「向量表 0x38 的下一条」—— 很可能是某个 `subs pc,lr,#4` 的 lr=0x40 | 能对上 |
| 3 | 若确认为某条返回路径，按 Z1 的更正重新评估那条路径的输入 | 能指出缺哪一步 |
