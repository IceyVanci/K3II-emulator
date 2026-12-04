"""定时器模型（0xF8100600）的回归。

依据是实测：0x02144078..0x02144090 这串写在启动期真的被执行过——

    +0x60C <- 1
    +0x600 <- 0x1869F   (99999)
    +0x604 <- 0x1869F
    +0x608 <- 7

形态是「加载值 / 比较值 / 控制（使能+中断+周期） / 清中断」四件套，
所以定时器就在 0xF8100600，周期 100000。

模型默认**关闭**：实测按固件写的周期让它自由跑，boot 会在 935,649 处早早跑飞
（连 Root 都打不出来）。它是正确的硬件补全，但当前 boot 还接不住。
"""

from k3ii.devices.clkctrl import ClockBlock
from k3ii.engine.cpu import Cpu


def test_timer_registers():
    d = ClockBlock()
    assert d.timer_period() == 0, "未启动时不该有周期"
    d.write(0x600, 0x1869F)
    d.write(0x608, 7)
    assert d.timer_period() == 100000


def test_timer_ack_clears_pending():
    d = ClockBlock()
    d.raise_irq(27)
    assert d.pending == 27
    d.write(0x60C, 1)
    assert d.pending == ClockBlock.NO_IRQ


def test_compare_register_still_consumes():
    """+0x604 的「写完读回 0」是旧实测结论，不能被定时器改动破坏。"""
    d = ClockBlock()
    d.write(0x604, 0x6E)
    assert d.word(0x604) == 0


def test_timer_is_off_by_default(image):
    cpu = Cpu(image, mode="strict", with_devices=True)
    stats = cpu.run(max_ins=400_000)
    assert cpu.timer_enable is False
    assert stats["timer_ticks"] == 0
