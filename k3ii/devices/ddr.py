"""DDR 控制器与 DDR-PHY（P3）。

依据 _analysis/R3-ddr.md 的实测：
  * 外设寄存器**不是「基址+偏移」访问**，而是每个寄存器各有一个绝对地址字面量；
  * **24 个轮询点**，去重后被轮询寄存器 12 个：0x2005{1,2,3,8,9,A}300 与 0x2006{1,2,3,8,9,A}300；
  * 比较方式是**整字等于 0x00000001**（不是位测试），且**没有超时计数**——
    任何一个不收敛就是死循环。

因此最小模型：这 12 个寄存器恒返回 0x00000001（表示该通道初始化完成），
其余偏移做普通影子存储。这个值来自 R3 对比较指令的实测，不是猜的。
"""

from ..bus.device import Device

READY = 0x00000001
STATUS_OFFSETS = (0x1300, 0x2300, 0x3300, 0x8300, 0x9300, 0xA300)


class _DdrBlock(Device):
    size = 0x10000

    def __init__(self) -> None:
        super().__init__()
        for off in STATUS_OFFSETS:
            self.set_word(off, READY)

    def write(self, off: int, value: int, size: int = 4):
        o = off & ~3
        self.accesses += 1
        if o in STATUS_OFFSETS:
            # 状态位由硬件给出，固件写入不改变「已完成」
            self.set_word(o, READY)
            return [(o, READY.to_bytes(4, "little"))]
        self.set_word(o, value)
        return None


class DdrController(_DdrBlock):
    name = "ddr-ctl"
    base = 0x20050000


class DdrPhy(_DdrBlock):
    name = "ddr-phy"
    base = 0x20060000


def all_devices():
    # 0x20051000 / 0x20052000 这些通道窗口落在控制器的 64 KiB 窗口内，不需要单独建。
    return [DdrController(), DdrPhy()]
