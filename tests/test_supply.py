
"""外设供位组件（k3ii/host/lvdrive.py::Supply）的验收。"""

import pytest

from k3ii.engine.cpu import Cpu
from k3ii.host.lvdrive import Supply, DEFAULT_VALUE


def test_rejects_busy_bit_value():
    """供位值低两位不能是 3——那会命中成像块的「忙」语义（踩过的坑）。"""
    with pytest.raises(ValueError):
        Supply(None, value=0xFF)
    with pytest.raises(ValueError):
        Supply(None, value=0x00000003)


def test_default_value_avoids_busy_bits():
    assert (DEFAULT_VALUE & 0x3) == 0


def test_supply_fills_unregistered_peripheral_reads(image):
    cpu = Cpu(image, mode="strict", with_devices=True)
    with Supply(cpu) as sup:
        assert len(sup) == 0
        cpu.timer_enable = True
        cpu.run(max_ins=4_000_000)
    # 4M 条指令内应当有未登记外设被读过（实测成像块在启动期读了 38 次）
    assert len(sup) > 0, "供位钩子一次都没触发，说明钩子没挂上"
    for addr in list(sup.addresses)[:50]:
        assert 0x20000000 <= addr < 0x30000000


def test_supply_scope_limits_addresses(image):
    cpu = Cpu(image, mode="strict", with_devices=True)
    with Supply(cpu, lo=0x20800000, hi=0x20810000) as sup:
        cpu.timer_enable = True
        cpu.run(max_ins=4_000_000)
    for addr in sup.addresses:
        assert 0x20800000 <= addr < 0x20810000
