import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '_analysis')
from doc_append import append_safely
append_safely('docs/PENTAX-K3II-自主推进记录-2026-12-05.md', '_analysis/_snip_m5f.md')
sec = [
    "",
    "### 2.7.3 2026-12-06 03:25 追记（硬件缺口已补、软件缺口定位）",
    "",
    "| 项 | 状态 |",
    "|---|---|",
    "| DPU ID 寄存器 `0x20800514` 读作 `0x20` | **已建模**（假设 H-DPU-3，见 `k3ii/devices/dpu.py` 注释；只读、写被忽略） |",
    "| 显示模块 init `0x024F3100` | **现在能返回 0**，并真的创建两个内核对象（状态块 `0x4041E878` 的 `+0x00/+0x04` 从 -1 变成 0x28/0x0A） |",
    "| `setmode 0x024F320C` | 需要**任务上下文**（它要拿锁）；host 探针调用一律返回 -5（`mvn r0,#4`） |",
    "| 显示任务行为 | 句柄 107 + bit0x01 = 按帧编程（12 个寄存器一次）；句柄 106 + bit0x01 = 每 2551 条踢一次 `0x20800500`；105/104 无响应 |",
    "| init / setmode 的调用者 | **七个事件位用例里命中数全为 0** ⇒ 属于从未被调度的服务层 |",
    "",
    "> 结论：屏幕的自然帧不再卡在「硬件没建模」，而是卡在「没有人调用 init/setmode」。",
    "",
]
body = chr(10).join(sec)
p = 'docs/PENTAX-K3II-缺失项总表-2026-12-05.md'
raw = io.open(p, encoding='utf-8').read()
io.open(p, 'w', encoding='utf-8', newline='').write(raw + body)
print('总表 %d -> %d' % (len(raw.encode('utf-8')), len((raw+body).encode('utf-8'))))
