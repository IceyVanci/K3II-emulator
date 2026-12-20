
"""USIO 的 DPU 串行口回环模型（H-USIO-RX-LOOP）。

对应实测：PC 0x025186FC 一族做的是「写一字节到 0x14 → 等 0x13 bit2 → 读 0x14 低 8 位」，
即写出去的东西能读回来。旧模型把 0x13 bit2 恒置 1，等于假装永远有数据；
新模型让它跟随「有没有未读走的数据」。
"""

import pytest

from k3ii.devices.usio import Usio, RX_DATA, STATUS, STATUS2


@pytest.fixture()
def dev():
    return Usio()


def test_rx_ready_is_clear_when_no_data(dev):
    """没有写过数据时，就绪位必须是 0——旧模型恒为 1，那等于一直在喂假数据。"""
    assert dev.mem[STATUS2] & 0x04 == 0


def test_write_raises_rx_ready(dev):
    dev.write(RX_DATA, 0x82, 2)
    assert dev.mem[STATUS2] & 0x04 == 0x04


def test_read_clears_rx_ready(dev):
    dev.write(RX_DATA, 0x82, 2)
    fixups = dev.on_read(RX_DATA)
    assert dev.mem[STATUS2] & 0x04 == 0
    assert fixups, "读之后必须返回延迟修正，把清位写回客户机内存"
    (off, data), = fixups
    assert off == STATUS2 & ~3
    assert data[STATUS2 - (STATUS2 & ~3)] & 0x04 == 0
    assert dev.rx_reads == 1


def test_second_read_without_write_is_not_ready(dev):
    """读一次就消费掉了；没再写之前不该再报就绪。"""
    dev.write(RX_DATA, 0x41, 2)
    dev.on_read(RX_DATA)
    assert dev.mem[STATUS2] & 0x04 == 0


def test_console_tx_path_unaffected(dev):
    """控制台 TX（0x54 / 0x5D）必须保持原样：0x5D bit2 恒为发送就绪。"""
    assert dev.mem[STATUS] == 0x04
    dev.write(0x54, ord("A"), 2)
    assert dev.mem[STATUS] == 0x04
    assert dev.get_text().endswith("A")


def test_write_to_rx_does_not_emit_console_text(dev):
    """0x14 是数据寄存器，不是控制台通道；写它不该产生控制台字符。"""
    before = dev.tx_count
    dev.write(RX_DATA, 0x41, 2)
    assert dev.tx_count == before
