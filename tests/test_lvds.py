
"""IO_PRO / LVDS 显示接口最小模型（k3ii/devices/lvds.py）的验收。

【命名依据】镜像里直接搜到的字符串：
    CProLvdsUnit @0x024C6160、CProRasterBufferUnit @0x024C4FEC、
    IO_PRO.LVDS.LVDSTRG @0x0266649A、IO_B2Y/CColorProcessDriver @0x02551DB2；
    "CImaging" 在镜像里**不存在**。
所以 0x20000000 是 LVDS 显示驱动接口，不是图像传感器前端。

【忙位语义依据】51 个等待谓词反汇编统一为
    ldr r0,[r0] ; ldr r0,[r0] ; and r0,#3 ; cmp r0,#3
    moveq r0,#1 ; movne r0,#0 ; bx lr
即 bits[1:0]==3 表示忙。模型假设 H-LVDS-INSTANT：启动即完成。
"""

import pytest

from k3ii.devices.lvds import LvdsUnit


@pytest.fixture()
def dev():
    return LvdsUnit()


def test_name_and_range(dev):
    assert dev.name == "lvds"
    assert dev.base == 0x20000000
    assert dev.size == 0x30000


def test_busy_bits_clear_on_read(dev):
    """写入 3（忙）之后读回必须是 0（已完成），否则 51 个等待循环会死等。"""
    dev.set_word(0x104, 0x3)
    assert dev.read(0x104) == 0x0
    assert dev.busy_cleared == 1


def test_non_busy_value_is_untouched(dev):
    for v in (0x0, 0x1, 0x2):
        dev.set_word(0x104, v)
        assert dev.read(0x104) == v
    assert dev.busy_cleared == 0


def test_only_low_two_bits_are_cleared(dev):
    """其它位必须原样保留——它们不是状态位。"""
    dev.set_word(0x104, 0x1234_0303 | 0x3)
    got = dev.read(0x104)
    assert (got & 0x3) == 0
    assert got & ~0x3 == 0x1234_0300


def test_doorbell_register_roundtrip(dev):
    """门铃 0x20000100：0x024C5388 写 1 启动、0x024C53A0 写 0 停止。"""
    dev.set_word(0x100, 0x1)
    assert dev.read(0x100) == 0x1
    dev.set_word(0x100, 0x0)
    assert dev.read(0x100) == 0x0
