# -*- coding: utf-8 -*-
"""EmulatorSession 的单测：用假机器，不需要镜像/检查点。"""

import threading

import pytest

from k3ii.ui import session as sess
from k3ii.ui import EmulatorSession, SessionError


class FakeRouter:
    def __init__(self, devices=None):
        self.devices = list(devices or [])


class FakeConsole:
    def __init__(self, text):
        self._text = text

    def get_text(self):
        return self._text


class FakeMachine:
    """只实现 describe()/advance() 需要的最小接口。"""

    def __init__(self, ins=1000, ticks=3):
        self.ins = ins
        self.timer_ticks = ticks
        self._stop_reason = "idle-wfi"
        self.router = FakeRouter([FakeConsole("Root")])
        self.resume_calls = []
        self.thread_names = []

    def resume(self, target):
        self.thread_names.append(threading.current_thread().name)
        self.resume_calls.append(int(target))
        advanced = int(target) - self.ins
        self.ins = int(target)
        return {"instructions": self.ins, "stop_reason": self._stop_reason,
                "advanced": advanced}


def make_session(machine=None):
    m = machine if machine is not None else FakeMachine()
    return EmulatorSession(machine_factory=lambda: m), m


def test_boot_returns_described_state():
    s, m = make_session()
    try:
        st = s.boot("cold")
    finally:
        s.close()
    assert st["ins"] == 1000 and st["ticks"] == 3
    assert st["stop"] == "idle-wfi"
    assert st["console"] == "Root"
    assert st["devices"] == 1


def test_run_advances_instructions_in_worker_thread():
    s, m = make_session()
    try:
        s.boot("cold")
        st = s.run(500)
    finally:
        s.close()
    assert m.ins == 1500
    assert st["ins"] == 1500
    assert m.resume_calls == [1500]
    assert all(name.startswith("k3ii-session") for name in m.thread_names)


def test_state_is_read_only_and_repeatable():
    s, m = make_session()
    try:
        s.boot("cold")
        a = s.state()
        b = s.state()
    finally:
        s.close()
    assert a == b
    assert m.ins == 1000          # 查询不应推进


def test_run_before_boot_raises():
    s, _m = make_session()
    try:
        with pytest.raises(SessionError):
            s.run(10)
    finally:
        s.close()


def test_unknown_boot_kind_raises():
    s, _m = make_session()
    try:
        with pytest.raises(SessionError):
            s.boot("nonsense")
    finally:
        s.close()


def test_custom_call_runs_in_worker():
    s, _m = make_session()
    try:
        s.boot("cold")
        name = s.call(lambda: threading.current_thread().name)
    finally:
        s.close()
    assert name.startswith("k3ii-session")


def test_worker_exception_propagates():
    def boom():
        raise RuntimeError("factory failed")
    s = EmulatorSession(machine_factory=boom)
    try:
        with pytest.raises(RuntimeError):
            s.boot("cold")
    finally:
        s.close()


def test_closed_session_refuses_work():
    s, _m = make_session()
    s.boot("cold")
    s.close()
    with pytest.raises(SessionError):
        s.run(10)


def test_checkpoint_loader_reports_missing_files(tmp_path):
    with pytest.raises(SessionError):
        sess.load_checkpoint_machine(tmp_path / "no.bin", tmp_path / "no.k3s")
    with pytest.raises(SessionError):
        sess.load_cold_machine(tmp_path / "no.bin")


# ---- R03：describe() 必须把固件字段带出来（假内存，不需要模拟器）----
class _FakeMu:
    def __init__(self, tick=1234, byte5=0xEF):
        self.tick = int(tick)
        self.byte5 = int(byte5)
        self.reads = []

    def mem_read(self, addr, size):
        from k3ii.host import fwstate as F
        self.reads.append((addr, size))
        if addr == F.TICK_FIELD:
            return self.tick.to_bytes(4, "little")[:size]
        if addr == F.KEY_STATUS:
            return bytes([0] * 5 + [self.byte5] + [0] * 7)[:size]
        raise RuntimeError("unmapped")


class FwMachine(FakeMachine):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.mu = _FakeMu()


def test_describe_includes_firmware_tick_and_key_byte():
    from k3ii.ui.session import describe
    st = describe(FwMachine())
    assert st["fw_tick"] == 1234
    assert st["key_byte5"] == 0xEF
    assert st["ticks"] == 3, "宿主计数仍然在"


def test_describe_without_memory_omits_firmware_fields():
    from k3ii.ui.session import describe
    st = describe(FakeMachine())          # 没有 mu
    assert "fw_tick" not in st and "key_byte5" not in st


def test_boot_exposes_firmware_fields_to_ui():
    s, m = make_session(FwMachine())
    try:
        st = s.boot("cold")
    finally:
        s.close()
    assert st.get("fw_tick") == 1234 and st.get("key_byte5") == 0xEF
