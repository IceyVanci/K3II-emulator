"""中断控制器使能门控的回归。

这一条来自一个很关键的实测：固件从 **ins=715,446** 起才开始写
0xF8101100..0xF8101120 那片「逐位置 1」的使能寄存器，
其中 0x1100 在 715,446 处写入 0x08000000（bit27），而定时器中断号正是 27。

也就是说：**在这之前硬件根本不会把定时器中断送到 CPU。**
我们此前不看使能位、一律投递，tick 在 20 万条指令时就打进来，
正好落在中断表还没准备好的时候，把 boot 打飞（console 变成空、只跑 93 万条）。
加上门控之后，投递时机才和硬件一致。
"""

from k3ii.devices.clkctrl import ClockBlock


def test_line_disabled_by_default():
    d = ClockBlock()
    assert d.line_enabled(27) is False


def test_enable_bits_accumulate():
    d = ClockBlock()
    d.write(0x1100, 0x08000000)
    assert d.line_enabled(27) is True
    assert d.line_enabled(28) is False
    d.write(0x1108, 0x00000004)
    assert d.line_enabled(2) is True


def test_enable_does_not_break_timer_registers():
    d = ClockBlock()
    d.write(0x600, 0x1869F)
    d.write(0x608, 7)
    d.write(0x1100, 1 << 27)
    assert d.timer_period() == 100000
    assert d.line_enabled(27) is True
