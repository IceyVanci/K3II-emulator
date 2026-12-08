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
