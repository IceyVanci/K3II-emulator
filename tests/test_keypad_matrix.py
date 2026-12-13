# -*- coding: utf-8 -*-
"""按键矩阵 24 位可寻址性 + 折叠字节 byte5 的验收（M26 追加；只新增本文件）。

【被测链路 · 实测口径】
  ① 24 位开关矩阵（C-Core）：
        组选通 = 0xD0002004 的 bit3 / bit4 / bit5（低有效），每组 8 位 ⇒ 3 × 8 = 24 位；
        应答器 = k3ii/engine/secondcore.py 的 attach_switch_matrix（外部矩阵芯片不在
        镜像里，属于"补缺失硬件"）。固件侧链路（见 tests/test_secondcore.py）：
            sample(mtx,g) = 0x0209BFE8 -> selectGroup 0x0209BE68 -> 串行读 0x010026D8
            -> 该组位图落到 mtx+g+0x09
  ② 折叠后的按键位图（宿主核）：
        KEY_STATUS = 0x0F002800（= KeyPad 的 13 字节状态缓冲）的 byte5：
        AF=bit0 / S2=bit1 / S1=bit4 / KEY8F=bit5 / KEY90=bit6 / KEY91=bit7，
        全松 = 0xFF；位为 0 = 按下（极性低有效）。读法 = k3ii/host/fwstate.py。

【复用，不重造】
  * tests/test_keypad.py       : cpu / pad 夹具，以及 _m22_byte5（mode 0 全量组装 byte5 段）、
                                 _m22_call_at / _m22_wire_byte5 探针与 M22_* 常量；
  * tests/test_host_fwstate.py : cpu 夹具（定时器已开、timer_irq=29），本文件里别名 fw_cpu；
  * tests/test_secondcore.py   : core 夹具 + _setup_full()（让 C-Core 自己把
                                 CMatrixSwitchService 构造出来）。
  pytest 允许从别的测试模块 import 夹具；刻意这样做，是为了让检查点 / 停点 / 超时这些
  口径与老测试**逐字一致**，而不是复制一份会各自漂移的夹具。

【边界】固件镜像只读；不改 k3ii/、不改老测试、不改 docs；所有断言都带组/位/键名，
失败时能直接看出是哪一个组合。
"""

import pytest

from k3ii.host import fwstate as F
from k3ii.host.keypad import (COLLAPSE_SEND, MATRIX_BITS, MATRIX_GROUPS,
                              SAMPLE_FN, KeyPad)

# ---- 复用既有夹具与辅助函数（见文件头"复用"一段）------------------------
from test_keypad import cpu, pad                                    # noqa: F401
from test_keypad import (M22_BYTE5_ENTRY, M22_BYTE5_STOP, OBJ,      # noqa: F401
                         _m22_byte5, _m22_call_at, _m22_wire_byte5)
from test_host_fwstate import cpu as fw_cpu                          # noqa: F401
from test_secondcore import _setup_full, core                        # noqa: F401
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R5

# byte5 的六位（与 fwstate.pressed_keys / test_keypad.M22_STATUS_BIT 同一张表；
# 这里只列出本文件用到的两个键位对，出处见文件头 ②）
BYTE5 = F.KEY_STATUS_BYTE
BIT_S1 = 4
BIT_KEY91 = 7


# ============================================================================
# ① 24/24 可寻址：3 组 × 8 位，由固件自己的 sample() 经应答器读回
# ============================================================================

@pytest.fixture(scope="module")
def matrix(core):
    """复用 test_secondcore._setup_full()：C-Core 跑到 CMatrixSwitchService 构造。

    返回 (core, mtx)。mtx 是固件构造的服务对象地址，它的 +g+0x09 是第 g 组的位图槽；
    初始注入三组全 0，之后每个测试用 core.set_matrix_group() 注入。
    """
    mtx, _sw = _setup_full(core, groups=(0x00, 0x00, 0x00))
    assert mtx, "C-Core 没跑到 CMatrixSwitchService 构造（0x0209BDE4），拿不到 mtx 对象"
    return core, mtx


def _sample_matrix(core, mtx, group):
    """让固件自己的 sample(mtx, group) 选通 + 串行读，读回 mtx+group+0x09。

    注意：core.call() 在这里返回 False（固件不走第二核探针的返回点 0x0D000FF0），
    所以判据只能是"位图槽里出现了注入值"，不能拿返回值当成功标志；
    每次调用后 matrix_fixes 会增加（应答器确实服务了一次读），调用方据此判断是不是
    "压根没读、只是残留旧值"。
    """
    before = core.matrix_fixes
    core.call(SAMPLE_FN, [mtx, group], limit=300_000)
    served = core.matrix_fixes - before
    got = core.u8(mtx + group + 0x09)
    return got, served


def test_all_24_matrix_bits_are_addressable(matrix):
    """3×8 全枚举：每一位单独注入后都必须被固件的 sample() 原样读回。

    覆盖口径：24/24 全部可寻址（不需要 xfail）。每个 (组,位) 组合前都把三组重设成
    "只有目标位为 1"，因此失败消息里的组号/位号就是真实出问题的那一格。
    """
    core, mtx = matrix
    assert (MATRIX_GROUPS, MATRIX_BITS) == (3, 24), (
        "矩阵口径变了：MATRIX_GROUPS=%r MATRIX_BITS=%r" % (MATRIX_GROUPS, MATRIX_BITS))
    addressed = 0
    for g in range(MATRIX_GROUPS):
        for b in range(8):
            want = 1 << b
            for gg in range(MATRIX_GROUPS):
                core.set_matrix_group(gg, want if gg == g else 0x00)
            got, served = _sample_matrix(core, mtx, g)
            assert served >= 1, (
                "组%d 位%d：注入 0x%02X 后应答器一次都没服务（matrix_fixes 没涨），"
                "说明这次 sample() 没走到串行读" % (g, b, want))
            assert got == want, (
                "组%d 位%d：注入 0x%02X，固件 sample() 读回 %r（应为 0x%02X）"
                % (g, b, want, got, want))
            addressed += 1
    assert addressed == MATRIX_BITS, (
        "只验证了 %d/%d 位，没有覆盖满 3×8" % (addressed, MATRIX_BITS))


def test_matrix_reads_back_the_injected_bitmap_and_groups_do_not_cross_talk(matrix):
    """注入 0x00 / 0xAA 原样读回；只给一组注入时另外两组必须仍是 0（应答器按选通组取位图）。"""
    core, mtx = matrix
    for gg in range(MATRIX_GROUPS):
        core.set_matrix_group(gg, 0x00)
    for g in range(MATRIX_GROUPS):
        got, _served = _sample_matrix(core, mtx, g)
        assert got == 0x00, "组%d 注入 0x00 应原样读回 0x00，实测 %r" % (g, got)

    core.set_matrix_group(1, 0xAA)
    for g in range(MATRIX_GROUPS):
        want = 0xAA if g == 1 else 0x00
        got, _served = _sample_matrix(core, mtx, g)
        assert got == want, (
            "只给组1 注入 0xAA 时组%d 应读回 0x%02X，实测 %r（组间串扰或选通没生效）"
            % (g, want, got))


# ============================================================================
# ② 全松 = 0xFF（快路径折叠 + mode 0 全量组装，两条独立路径）
# ============================================================================

def test_all_released_byte5_is_0xff(pad):
    """所有键松开时 byte5 必须是 0xFF —— 固件写出来的值，不是宿主填的。

    两条独立证据：
      a) mode 0 全量组装段（0x0209CA18..0x0209CA7C）算出的待写字节 = 0xFF；
      b) 真固件的快路径（mode 2/3）把 0xFF 真的写进 0x0F002800 的 byte5，
         fwstate 从同一块内存读回来也是 0xFF，且反推不出任何按下的键。
    """
    # a) 复用 test_keypad 的 _m22_byte5：它已经等价于 0x0209CA04 的 mov r5,#0xff
    assembled = _m22_byte5(pad, None)
    assert assembled == 0xFF, (
        "全松时 mode 0 组装段算出的 byte5 应为 0xFF，实测 0x%02X" % assembled)

    # b) 真折叠：两条快路径各自只更新自己那一位，全松时两位都应保持 1
    for mode in (2, 3):
        pad.release_all()
        pad.clear_status()
        r = pad.collapse(mode)
        assert r["stopped_at"] == COLLAPSE_SEND, (
            "mode%d 折叠没停在提交点之后：%r" % (mode, r["stopped_at"]))
        assert r["status"][BYTE5] == 0xFF, (
            "全松时 mode%d 折叠后 byte5 应为 0xFF，实测 0x%02X"
            % (mode, r["status"][BYTE5]))
        assert F.key_status_byte5(pad.cpu) == 0xFF, (
            "fwstate 从 0x%08X+%d 读到的全松 byte5 应为 0xFF，实测 %r"
            % (F.KEY_STATUS, BYTE5, F.key_status_byte5(pad.cpu)))
        assert F.pressed_keys(pad.cpu) == [], (
            "全松时不该反推出任何按下的键，实测 %r" % (F.pressed_keys(pad.cpu),))


def _byte5_with(pad, names):
    """复用 _m22_byte5 的同一条 mode 0 探针，但允许**多个键同时按下**。

    _m22_byte5(pad, name) 只收一个键名；这里只加"按多个键"这一层，
    接线（_m22_wire_byte5）、直调（_m22_call_at）、停点（M22_BYTE5_STOP）全部沿用。
    """
    _m22_wire_byte5(pad)
    pad.release_all()
    for n in names:
        pad.press(n)
    pad.clear_status()
    out = _m22_call_at(pad, M22_BYTE5_ENTRY, r4=OBJ,
                       preset={UC_ARM_REG_R5: 0xFF},   # = 0x0209CA04 mov r5,#0xff
                       stop_pcs=(M22_BYTE5_STOP,))
    assert out["stop_at"] == M22_BYTE5_STOP, (
        "keys=%r 时 byte5 段没走到停点 0x%08X（reason=%r）"
        % (names, M22_BYTE5_STOP, out["reason"]))
    return out["r5"]


# ============================================================================
# ③ 两键同按 => 两个位都亮（0xFF 的那两位被清），其余四位保持 1
# ============================================================================

def test_two_keys_folded_write_two_bits_into_key_status(pad):
    """S1 + KEY91 同按：两条真固件快路径依次写进 0x0F002800，byte5 变成 0x6F。

    这是"同一个状态缓冲里两位同时亮"的直接证据：mode 3 先写 bit4=0，
    mode 2 是 byte 级读改写（test_keypad 已钉过它不碰别的位），于是 bit7 清 0 时 bit4 仍是 0。
    """
    pad.release_all()
    pad.clear_status()
    pad.press("S1")
    pad.press("KEY91")
    r3 = pad.collapse(3)                       # 资源 0x42 -> byte5.bit4
    assert r3["stopped_at"] == COLLAPSE_SEND, "mode3 没停在 0x%08X" % COLLAPSE_SEND
    assert (r3["status"][BYTE5] >> BIT_S1) & 1 == 0, (
        "S1 按下后 byte5.bit%d 必须为 0，实测 byte5=0x%02X" % (BIT_S1, r3["status"][BYTE5]))
    r2 = pad.collapse(2)                       # 资源 0x91 -> byte5.bit7
    assert r2["stopped_at"] == COLLAPSE_SEND, "mode2 没停在 0x%08X" % COLLAPSE_SEND

    want = 0xFF & ~(1 << BIT_S1) & ~(1 << BIT_KEY91)
    assert want == 0x6F
    got = r2["status"][BYTE5]
    assert got == want, (
        "S1+KEY91 同按后 byte5 应为 0x%02X（bit%d 与 bit%d 清 0），实测 0x%02X"
        % (want, BIT_S1, BIT_KEY91, got))
    assert F.key_status_byte5(pad.cpu) == want, (
        "fwstate 从 0x%08X 读到的 byte5 应为 0x%02X，实测 %r"
        % (F.KEY_STATUS, want, F.key_status_byte5(pad.cpu)))
    assert F.pressed_keys(pad.cpu) == ["S1", "KEY91"], (
        "fwstate 反推出的按键应为 ['S1','KEY91']，实测 %r" % (F.pressed_keys(pad.cpu),))


@pytest.mark.parametrize("names,cleared", [
    (("AF", "S2"), (0, 1)),          # 同一寄存器 0xD0002054 的 bit0/bit1
    (("S1", "KEY91"), (BIT_S1, BIT_KEY91)),   # 与上面那条快路径测试交叉验证
])
def test_full_assembly_byte5_two_keys_clear_exactly_two_bits(pad, names, cleared):
    """mode 0 全量组装段对"两键同按"的结论：只清这两位，其余四位保持 1。"""
    got = _byte5_with(pad, names)
    mask = 0
    for bit in cleared:
        mask |= 1 << bit
    want = 0xFF & ~mask
    assert got == want, (
        "%s 同按后 byte5 应为 0x%02X（清 bit%d/bit%d），实测 0x%02X"
        % ("+".join(names), want, cleared[0], cleared[1], got))
    for bit in cleared:
        assert (got >> bit) & 1 == 0, (
            "%s 同按时 bit%d 没有被清（byte5=0x%02X）" % ("+".join(names), bit, got))
    others = [b for b in range(8) if b not in cleared]
    for bit in others:
        assert (got >> bit) & 1 == 1, (
            "%s 同按时不该动 bit%d（byte5=0x%02X）" % ("+".join(names), bit, got))


# ============================================================================
# ④ 同源：同一台机器、同一次固件运行里取 tick 与 byte5
# ============================================================================

def test_tick_and_byte5_come_from_the_same_firmware_run(fw_cpu):
    """tick（0x403081E0）与 byte5（0x0F002800+5）在同一次运行里读，都是固件写、宿主读。

    做法：在 fw_cpu（定时器已开，复用 test_host_fwstate 的夹具）上让固件折叠一次
    S1 -> byte5=0xEF，然后读 tick 与 byte5；再让同一台机器继续跑 3 个定时器周期，
    两个读数仍来自同一个实例：
      * tick 必须前进（固件自己的计数在走）；
      * byte5 必须保持不变（折叠写进去的值没被别的东西重写）；
      * fwstate 读到的 13 字节必须与 KeyPad 自己那块状态缓冲逐字节相同（同一块内存）。
    读取都发生在机器停住的时候，所以两个字段来自同一个一致快照，不存在"两次运行拼起来"。
    """
    assert F.KEY_STATUS == 0x0F002800, "KEY_STATUS 实测值变了：0x%08X" % F.KEY_STATUS
    assert F.TICK_FIELD == 0x403081E0, "TICK_FIELD 实测值变了：0x%08X" % F.TICK_FIELD

    pad_ = KeyPad(fw_cpu)                 # 同一台机器的宿主侧按键层
    pad_.set_buttons(0)
    pad_.release_all()
    pad_.clear_status()
    pad_.press("S1")
    folded = pad_.collapse(3)
    assert folded["stopped_at"] == COLLAPSE_SEND, (
        "mode3 折叠没停在 0x%08X：%r" % (COLLAPSE_SEND, folded["stopped_at"]))
    assert folded["status"][BYTE5] == 0xEF, (
        "S1 按下时折叠出的 byte5 应为 0xEF，实测 0x%02X" % folded["status"][BYTE5])

    tick0 = F.firmware_tick(fw_cpu)
    byte50 = F.key_status_byte5(fw_cpu)
    assert tick0 is not None, "同一台机器上读不到 tick 字段 0x%08X" % F.TICK_FIELD
    assert tick0 > 0, "固件 tick 应为正数，实测 %r" % (tick0,)
    assert byte50 == 0xEF, "同一台机器上读到的 byte5 应为 0xEF，实测 %r" % (byte50,)
    assert F.key_status(fw_cpu) == pad_.status(), (
        "fwstate 读到的 13 字节与 KeyPad 状态缓冲不是同一块内存：%r vs %r"
        % (F.key_status(fw_cpu), pad_.status()))

    n0 = fw_cpu.ins
    fw_cpu.run(entry=fw_cpu.mu.reg_read(UC_ARM_REG_PC), max_ins=n0 + 300_000)

    tick1 = F.firmware_tick(fw_cpu)
    byte51 = F.key_status_byte5(fw_cpu)
    assert tick1 > tick0, (
        "同一台机器再跑 30 万条后 tick 必须前进（%r -> %r）" % (tick0, tick1))
    assert byte51 == byte50 == 0xEF, (
        "tick 前进时 byte5 应保持不变（S1 仍按着，0xEF），实测 %r -> %r" % (byte50, byte51))
    assert F.pressed_keys(fw_cpu) == ["S1"], (
        "同一快照里反推出的按键应为 ['S1']，实测 %r" % (F.pressed_keys(fw_cpu),))
