# -*- coding: utf-8 -*-
import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
p = 'README.md'
raw = io.open(p, encoding='utf-8').read()
b0 = len(raw.encode('utf-8'))
ls = raw.split(chr(10))
i0 = None; i1 = None
for i, ln in enumerate(ls):
    if ln.startswith('> * **屏幕显示：'):
        i0 = i
    if i0 is not None and ln.startswith('> * **C-Core（第二核）：'):
        i1 = i
        break
assert i0 is not None and i1 is not None and i1 > i0, (i0, i1)
new_block = [
    "> * **屏幕显示：链路已闭合，自然帧未达成。**",
    ">   * **能做**：零补丁直调固件的层上传函数 `0x024F4D14` —— 提交寄存器 `0x2080001C` 被写成 `(M<<8)|N`，",
    ">     五个层窗口与字节展开窗口都被写，DPU 模型捕获到帧并导出 2048×368 调试图。",
    ">     代码 `k3ii/host/display.py`，验收 `tests/test_host_display.py`（8 项），演示 `python run_demo.py --screen`。",
    ">   * **不能**：出自然帧。显示任务（事件句柄 105/106/107）整场收不到事件；P-cold 全程显示控制器**零读写**；",
    ">     强行唤醒后不是在 pump `0x024F4ABC` 里空转（约每 4,500 条一次，写 12 个寄存器全零，计数器 `+0x50/+0x38` 一路下溢），",
    ">     就是被 `drv_upload 0x024F41A8` 的门禁挡回（能力 `[fp]`/`[fp+4]` 为 0、描述符 `+0x10` 为 -8、描述符宽为 0）。",
    ">   * **为什么**：内嵌 C-Core 子程序里**没有任何**显示驱动结构的引用（0 处）——缺的是 A9 侧的显示服务/UI 层状态，",
    ">     它由从未被投递的事件驱动。详见 [方向评估 v8.0](docs/PENTAX-K3II-方向评估-v8.0-2026-12-05.md) §7 与总表 §2.7。",
]
ls = ls[:i0] + new_block + ls[i1:]
txt = chr(10).join(ls)
txt = txt.replace('# 155 项', '# 164 项')
txt = txt.replace('（22 万字节，末尾有索引）', '（%d 万字节，末尾有索引与恢复指引）' % (len(txt.split(chr(10))[0:0]) and 0 or 0))
io.open(p, 'w', encoding='utf-8', newline='').write(txt)
print('README %d -> %d 字节' % (b0, len(txt.encode('utf-8'))))
