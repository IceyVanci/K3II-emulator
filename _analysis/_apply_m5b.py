# -*- coding: utf-8 -*-
import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '_analysis')
from doc_append import append_safely
append_safely('docs/PENTAX-K3II-自主推进记录-2026-12-05.md', '_analysis/_snip_m5b.md')
append_safely('docs/PENTAX-K3II-方向评估-v8.0-2026-12-05.md', '_analysis/_snip_v8.md')
sec = [
    "",
    "---",
    "",
    "## 2.7 显示的完整阻塞链（2026-12-06 实测，替代此前 D1–D4 的表述）",
    "",
    "D1–D4 记录的是「现象」（任务收不到事件、上传被拒、字段无 setter）。本节记录**因果链**与**唯一写点**。",
    "",
    "| 环节 | 实测事实 | 谁写 / 谁该写 |",
    "|---|---|---|",
    "| ① 显示模式从未设置 | `0x4041E8D0` 的 `[0]`/`[4]`（上传能力）在 P-cold 与 P-tick 全程都是 **0**；pump 结构 `0x4041E878` 的 `+0x58/+0x5C` 也是 0 | 唯一写点 `0x024F342C`（`str r2,[r1]`，源 `r4+0x1C/0x20`），其调用者**整场未被调用** |",
    "| ② 描述符从未被填 | `drv_upload` 收到的描述符 `0x40B6280C`：`+0x10 = -8`（由 `0x027957D8` 写）、`+8`（宽）= 0 | 应由显示任务 / UI 层填 |",
    "| ③ 门禁全部失败 | `0x024F41A8` 依次检查：参数 → `byte[r8]∈[2,0x3F]` → `[fp]`/`[fp+4]` 能力 → 宽/高 ∈`[0x20,0x1E0]` 且对齐；实测停在 `0x024F42A8`（宽 < 0x20） | 结果：`layer_upload 0x024F4D14` **0 次** |",
    "| ④ 根因 | 事件句柄 105/106/107 整场零投递 ⇒ 显示任务不跑配置/绘制代码 | — |",
    "| ⑤ 反证 | 内嵌 C-Core 子程序 `[0x020DAC60,0x020E84E8)` 内对 `0x4041E878 / 0x404A7900 / 0x2080xxxx / 0x40484708` 的引用 **0 处** | 缺的是 A9 侧 UI/服务层状态 |",
    "",
    "### 2.7.1 已经闭环的部分（可以交付的说法）",
    "",
    "**「驱动 → 显示控制器」这一段是通的。** 零补丁直调固件自己的层上传函数 `0x024F4D14`：",
    "提交寄存器 `0x2080001C` 被写成 `(M<<8)|N`、五个层窗口与字节展开窗口都被写、DPU 模型捕获帧并导出调试图。",
    "代码 `k3ii/host/display.py`，验收 `tests/test_host_display.py`（8 项），演示 `python run_demo.py --screen`。",
    "",
    "**未闭环的是「帧生产者」**：真机的帧来自 UI/取景管线，它由从未投递的事件驱动。",
    "",
    "### 2.7.2 若要把 ① ② 补上，按这个顺序查",
    "",
    "1. 找 `0x024F342C` 的调用者（`bl` 扫描 + 动态钩子），确认它是否只差一个事件位；",
    "2. 若它挂在事件上，查该事件句柄的生产者是否就是 105/106/107 那一族；",
    "3. 若生产者在 C-Core，则屏显止步于「链路闭合 + 合成帧」，如实写入交付说明，不再投入。",
    "",
    "> 注意：**不要**再用「给描述符补几何字段」这条路（M4-A 三例已否证），也不要把 -8 当成单一错误码。",
]
body = chr(10).join(sec)
p = 'docs/PENTAX-K3II-缺失项总表-2026-12-05.md'
raw = io.open(p, encoding='utf-8').read()
io.open(p, 'w', encoding='utf-8', newline='').write(raw + body + chr(10))
print('总表 %d -> %d 字节' % (len(raw.encode('utf-8')), len((raw+body).encode('utf-8'))))
