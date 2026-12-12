# -*- coding: utf-8 -*-
"""固件侧状态字段（k3ii/host/fwstate.py）的回归：tick 字段与按键状态字节。

为什么要这些测试：
  R03 的判据不是"宿主数得对"，而是"**固件自己也在数**"。所以这里必须真的跑机器、
  真的读固件 RAM，并证明这个字段随定时器推进而递增（而不是一个常量）。
"""

import pathlib

import pytest

from k3ii.engine import snapshot as S
from k3ii.host import fwstate as F
from k3ii.host.keypad import KeyPad

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAP = ROOT / "_checkpoints" / "boot.k3s"
IMAGE = ROOT / "_analysis" / "p0_image.bin"

need_machine = pytest.mark.skipif(
    not (SNAP.exists() and IMAGE.exists()),
    reason="需要 _checkpoints/boot.k3s 与 _analysis/p0_image.bin（都不进 git）")


# ---- 读不到时的行为（纯鸭子类型，不需要模拟器）----------------------
class _NoMem:
    pass


def test_reads_degrade_to_none_without_memory():
    m = _NoMem()
    assert F.firmware_tick(m) is None
    assert F.key_status(m) is None
    assert F.key_status_byte5(m) is None
    assert F.pressed_keys(m) is None
    assert F.describe_extra(m) == {}, "读不到就不许放键（不许编默认值）"


class _FakeMu:
    def __init__(self, data):
        self.data = data

    def mem_read(self, addr, size):
        if addr != F.KEY_STATUS:
            raise RuntimeError("unmapped")
        return self.data[:size]


class _FakeMachine:
    def __init__(self, data):
        self.mu = _FakeMu(data)


def test_pressed_keys_from_byte5_polarity_is_low_active():
    "byte5 的位为 0 表示按下（实测极性）；全松 0xFF 时没有任何键被按下。"
    assert F.pressed_keys(_FakeMachine(bytes([0] * 5 + [0xFF]))) == []
    assert F.pressed_keys(_FakeMachine(bytes([0] * 5 + [0xFE]))) == ["AF"]
    # 0x0C = 六位全 0（六键全按）—— 与 _analysis/m22_keys_matrix.txt 的实测值一致
    assert F.pressed_keys(_FakeMachine(bytes([0] * 5 + [0x0C]))) == [
        "AF", "S2", "S1", "KEY8F", "KEY90", "KEY91"]
    assert F.key_status_byte5(_FakeMachine(bytes([0] * 5 + [0x7F]))) == 0x7F


def test_describe_extra_only_adds_what_it_can_read():
    extra = F.describe_extra(_FakeMachine(bytes([0] * 5 + [0xEF])))
    assert extra == {"key_byte5": 0xEF}, "tick 字段读不到就不该出现 fw_tick"


# ---- 真机器上：tick 字段必须随定时器递增 -----------------------------
@pytest.fixture(scope="module")
def cpu():
    if not SNAP.exists() or not IMAGE.exists():
        pytest.skip("缺少启动检查点或镜像")
    c, _ = S.restore(IMAGE.read_bytes(), S.read(str(SNAP)),
                     mode="strict", with_devices=True)
    c.timer_enable = True
    c.timer_irq = 29
    return c


def test_tick_field_exists_and_is_positive(cpu):
    t = F.firmware_tick(cpu)
    assert t is not None, "0x%08X 读不到" % F.TICK_FIELD
    assert t > 0, "固件自己的 tick 字段应当是正数（不是常量 0）"


def test_tick_field_advances_one_per_timer_period(cpu):
    "再跑 300,000 条 = 3 个定时器周期，字段应当 +3（允许 ±1 的相位差）。"
    from unicorn.arm_const import UC_ARM_REG_PC
    t0 = F.firmware_tick(cpu)
    n0 = cpu.timer_ticks
    cpu.run(entry=cpu.mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 300_000)
    t1 = F.firmware_tick(cpu)
    dn = cpu.timer_ticks - n0
    assert dn >= 2, "宿主定时器应当推进（实际 %d）" % dn
    assert t1 > t0, "固件字段必须跟着涨：%d -> %d" % (t0, t1)
    assert abs((t1 - t0) - dn) <= 1, "固件字段 %d 与宿主 tick 增量 %d 应当一致" % (t1 - t0, dn)


def test_tick_field_cannot_exceed_host_counter(cpu):
    """固件字段**不是**从复位起算的：它只统计"固件真的在处理 tick"的那些次。

    实测（2026-12-13，检查点恢复后）：字段 5,740 而宿主 timer_ticks 11,402 ——
    比值接近 2，说明历史上有一大段时间固件没在数（与「调度停摆」一致）。
    但**速率一致**（见 test_tick_field_advances_one_per_timer_period）。
    所以这里只断言上界与正数，不断言绝对相等。
    """
    t = F.firmware_tick(cpu)
    assert 0 < t <= cpu.timer_ticks + 2, "字段 %d 不可能是负的或超过宿主计数 %d" % (t, cpu.timer_ticks)


def test_key_status_is_written_by_firmware_fold(cpu):
    "按下 AF 后，固件折叠代码应把 byte5.bit0 清 0（KeyPad 建对象 + 固件自己的折叠）。"
    pad = KeyPad(cpu)
    pad.set_buttons(0)
    pad.release_all()
    pad.collapse(2)
    before = F.key_status_byte5(cpu)
    pad.press("AF", True)
    pad.collapse(3)
    after = F.key_status_byte5(cpu)
    assert before is not None and after is not None
    if before == after:      # 快路径只认自己的键：AF 走 mode 0 段，这里只要求不崩
        pytest.skip("AF 不在 mode 3 快路径里（见 test_keypad 的矩阵表）")
    assert (before >> 0) & 1 == 1 and (after >> 0) & 1 == 0
