
"""宿主侧探针层（k3ii/host/probe.py）的验收。

这些测试同时充当「实测记录」：里面每个地址都必须能在文档里找到出处。
"""

import pytest

from k3ii.engine.cpu import Cpu
from k3ii.host.probe import (GuestCall, OBJECT_TABLE, OBJECT_STRIDE,
                             TCB_TABLE, TCB_STRIDE, STATE_WAITING)


# ---- 纯换算：不需跑固件 ---------------------------------------------

def test_object_address_matches_measured_layout():
    """实测：0x40A02B28 的句柄是 0x9A（s2_syncobj.md §C.1）。"""
    assert GuestCall.object_address(0x9A) == 0x40A02B28
    assert GuestCall.object_address(1) == OBJECT_TABLE
    assert GuestCall.object_handle(0x40A02B28) == 0x9A


def test_object_handle_roundtrip_over_table():
    for h in (1, 2, 0x6A, 0x9A, 210):
        assert GuestCall.object_handle(GuestCall.object_address(h)) == h


def test_tcb_layout():
    """实测：槽 66（呈现泵）TCB = 0x409FBDE8。"""
    assert GuestCall.tcb(0) == TCB_TABLE
    assert GuestCall.tcb(66) == 0x409FBDE8
    assert GuestCall.tcb(66) == TCB_TABLE + 66 * TCB_STRIDE
    assert TCB_STRIDE == 0xF0
    assert OBJECT_STRIDE == 0x20


def test_post_event_rejects_out_of_range():
    class _Fake:
        mu = None
    gc = GuestCall.__new__(GuestCall)
    gc.cpu = _Fake()
    with pytest.raises(ValueError):
        gc.post_event(0)
    with pytest.raises(ValueError):
        gc.post_event(211)


# ---- 需要跑固件 -----------------------------------------------------

@pytest.fixture(scope="module")
def booted(image):
    """用启动检查点（ins=1.14e9）恢复：那时任务表才建满。

    注意不能只跑到严格基线（3.54M）——那时系统刚进 idle-wfi，
    89 个任务的创建还没完成（实测只有 2 个槽非空）。
    """
    import pathlib
    from k3ii.engine import snapshot as S
    snap_path = pathlib.Path(__file__).resolve().parents[1] / "_checkpoints" / "boot.k3s"
    if not snap_path.exists():
        pytest.skip("启动检查点不存在: %s" % snap_path)
    cpu, _ = S.restore(image, S.read(str(snap_path)), mode="strict", with_devices=True)
    return cpu


def test_guest_call_returns_from_trivial_function(booted):
    """0x024F4044 = ldr r0,[pc,#..]; ldr r0,[r0,#0x18]; bx lr（显示驱动全局的取字段）。"""
    gc = GuestCall(booted)
    assert gc.call(0x024F4044, [], 50_000) is True


def test_task_helpers_read_real_tcb(booted):
    gc = GuestCall(booted)
    # 启动完成后系统进入空闲：绝大多数任务处于「等待」
    waiting = gc.waiting_slots()
    assert len(waiting) > 50, "启动完成后应当有大量任务在等待，实测 86 个"
    # 等待对象都落在内核同步区所在的 RAM 段。
    # 实测有两类等待对象：
    #   1) 210 项对象表内（0x40A01808 + (h-1)*0x20，容量取自 [0x403080D8]=0xD2）；
    #   2) 表外 0x40A03248 之后的另一组结构（任务邮箱/消息队列，如任务的 main 0x026FEA50 用的）。
    # 所以这里只断言落在 0x40A00000-0x40B00000 这一段，不去猜具体类型。
    for slot in waiting[:10]:
        wo = gc.task_wait_object(slot)
        if wo:
            assert 0x40A00000 <= wo < 0x40B00000, "等待对象应在内核对象区: 0x%08X" % wo


def test_guest_call_restores_state(booted):
    """探针不能污染 CPU 现场，否则后续运行不确定。"""
    from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_SP
    gc = GuestCall(booted)
    uc = booted.mu
    cpsr0 = uc.reg_read(UC_ARM_REG_CPSR)
    sp0 = uc.reg_read(UC_ARM_REG_SP)
    gc.call(0x024F4044, [], 50_000)
    assert uc.reg_read(UC_ARM_REG_CPSR) == cpsr0
    assert uc.reg_read(UC_ARM_REG_SP) == sp0
