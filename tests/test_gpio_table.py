"""固件自建的 GPIO 引脚表（回归钉）。

发现过程见 _analysis/P10-gpio-table.md：把 0x02703C78 的回调体
（ldr r0,[r4,#0x14] / ldr r1,[r0] / ldr r2,[r4,#0x24] / orr / str）
当成「描述符 +0x14=寄存器地址、+0x24=位掩码」的形状，扫堆就扫出了整张表。

这张表是**固件自己给出的引脚清单**，不是我们猜的，所以值得钉住：
  * 165 个单比特引脚描述符
  * 分布在 28 个寄存器 0xD0002100 + n*4
  * 描述符步长 0x48

如果哪天 RAM 建模或堆布局变了，这个测试会立刻红。
"""

from k3ii.engine.cpu import Cpu


def _descriptors(uc, lo=0x40B10000, hi=0x40B30000):
    out = []
    for a in range(lo, hi, 4):
        try:
            v = int.from_bytes(uc.mem_read(a, 4), "little")
        except Exception:
            continue
        if not (0xD0002000 <= v < 0xD0003000):
            continue
        obj = a - 0x14
        if obj < lo or obj + 0x28 > hi:
            continue
        try:
            mask = int.from_bytes(uc.mem_read(obj + 0x24, 4), "little")
        except Exception:
            continue
        if mask and (mask & (mask - 1)) == 0 and mask <= 0x80:
            out.append((obj, v, mask))
    return out


def test_firmware_builds_gpio_pin_table(image):
    cpu = Cpu(image, mode="strict", with_devices=True)
    cpu.run(max_ins=4_000_000)
    desc = _descriptors(cpu.mu)
    regs = {d[1] for d in desc}
    assert len(desc) == 165, "引脚描述符数量变了: %d" % len(desc)
    assert len(regs) == 28, "GPIO 寄存器数量变了: %d" % len(regs)
    assert 0xD0002108 in regs
    # 步长 0x48：同一寄存器下相邻引脚固定相隔 0x48
    same = sorted(d[0] for d in desc if d[1] == 0xD0002108)
    assert len(same) == 8
    assert all(b - a == 0x48 for a, b in zip(same, same[1:]))


def test_gpio_is_not_polled_during_boot(image):
    """启动阶段固件不轮询 GPIO——按键扫描还没起来（负面结果，必须钉住）。"""
    import unicorn
    from unicorn import UC_MEM_READ, UC_HOOK_MEM_READ

    cpu = Cpu(image, mode="strict", with_devices=True)
    reads = {}

    def on_read(uc, access, address, size, value, user):
        if 0xD0002000 <= address < 0xD0003000:
            off = address - 0xD0002000
            reads[off] = reads.get(off, 0) + 1

    cpu.mu.hook_add(UC_HOOK_MEM_READ, on_read)
    cpu.run(max_ins=4_000_000)
    assert reads, "整块 GPI0 一次都没被读，说明扫描口径坏了"
    assert max(reads.values()) <= 8, "出现高频轮询，说明按键扫描已经起来了: %s" % reads
