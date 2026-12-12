# -*- coding: utf-8 -*-
"""固件侧状态字段（R03「状态值交回固件」）。

【为什么要有这个模块】
  直到 2026-12-12，界面上所有数字都来自**宿主**计数器（`cpu.timer_ticks`、`machine.ins`）。
  R03 要证明的不是"宿主数得对"，而是"**固件自己也在数**"——于是要读固件 RAM 里的字段。

【实测（2026-12-13，_analysis/m23_tick_field.py + m23_tick_writer.py）】
  * 固件 tick 计数：**0x403081E0**（DRAM），由 `pc=0x0213997C` 每 100,000 条指令 +1；
    实测序列：ins 1,700,179 -> 15、1,800,179 -> 16、1,900,297 -> 17、2,000,179 -> 18，
    与宿主 `timer_ticks` 同步（启动时差 1，见下）。
  * 按键状态：KeyPad 建的对象里 13 字节状态缓冲（`0x0F002800`），其中 byte5 是**固件折叠代码**
    写进去的按键位图（AF=b0 / S2=b1 / S1=b4 / 8F=b5 / 90=b6 / 91=b7，全松 = 0xFF）。
    位定义出处：`_analysis/m22_keys_matrix.py` 与 test_keypad.py。

【边界】
  * 读不到就返回 None，绝不编默认值（界面上显示 "-"）；
  * 这两个字段都是**固件写、宿主读**；宿主不写它们（除了 KeyPad 建对象那一步）。
"""

TICK_FIELD = 0x403081E0
TICK_WRITER = 0x0213997C          # 定时器 IRQ 处理链里递增它的 PC（实测）
TICK_PERIOD_INS = 100_000         # 每 100,000 条指令 +1（= 宿主 timer_period）

KEY_STATUS = 0x0F002800           # KeyPad 对象里的 13 字节状态缓冲（= OBJ + 0x800）
KEY_STATUS_LEN = 13
KEY_STATUS_BYTE = 5               # byte5 = 按键位图；全松 0xFF


def read_bytes(machine, addr, size):
    "从机器内存读 N 字节；任何异常都返回 None（鸭子类型：假机器也能用）。"
    mu = getattr(machine, "mu", None)
    if mu is None:
        return None
    try:
        return bytes(mu.mem_read(int(addr), int(size)))
    except Exception:
        return None


def read_u32(machine, addr):
    raw = read_bytes(machine, addr, 4)
    if raw is None:
        return None
    return int.from_bytes(raw, "little")


def firmware_tick(machine):
    "固件自己的 tick 计数（0x403081E0）；读不到返回 None。"
    return read_u32(machine, TICK_FIELD)


def key_status(machine):
    "固件折叠代码写出的 13 字节按键状态；读不到返回 None。"
    return read_bytes(machine, KEY_STATUS, KEY_STATUS_LEN)


def key_status_byte5(machine):
    "按键位图字节（全松 0xFF）；读不到返回 None。"
    raw = key_status(machine)
    return None if raw is None else raw[KEY_STATUS_BYTE]


def pressed_keys(machine):
    """由 byte5 反推"哪些键当前是按下"。

    位为 0 表示按下（极性实测：低=按下）。返回键名列表；读不到返回 None。
    键名与位的对应见 tests/test_keypad.py 的矩阵表；这里只做纯映射，不猜别的键。
    """
    b = key_status_byte5(machine)
    if b is None:
        return None
    out = []
    for name, bit in (("AF", 0), ("S2", 1), ("S1", 4), ("KEY8F", 5), ("KEY90", 6), ("KEY91", 7)):
        if not (b >> bit) & 1:
            out.append(name)
    return out


def describe_extra(machine):
    "给 UI 状态字典补充固件字段（读不到就不放键，绝不填假值）。"
    out = {}
    t = firmware_tick(machine)
    if t is not None:
        out["fw_tick"] = t
    b = key_status_byte5(machine)
    if b is not None:
        out["key_byte5"] = b
    return out
