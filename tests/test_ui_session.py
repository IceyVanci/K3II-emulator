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


class _ErrorMachine(FakeMachine):
    """第一次 resume 只前进 1 条并报 uc-error；若 _run_worker 继续逐条重试会卡 100k 次。"""

    def __init__(self):
        super().__init__(ins=1000)
        self.err_resumes = 0

    def resume(self, target):
        self.err_resumes += 1
        if self.err_resumes == 1:
            self.ins += 1
            self._stop_reason = "uc-error"
            return {"instructions": self.ins, "stop_reason": "uc-error",
                    "error": "Invalid instruction (UC_ERR_INSN_INVALID)"}
        return super().resume(target)


def test_run_breaks_on_uc_error_instead_of_retrying_to_target():
    """v34.1：advance 报 uc-error 时立刻收尾（否则自动刷新卡死 UI worker）。"""
    import time
    m = _ErrorMachine()
    s, _ = make_session(m)
    try:
        s.boot("cold")
        t0 = time.time()
        st = s.run(10 ** 6)
        dt = time.time() - t0
    finally:
        s.close()
    assert dt < 2.0
    assert m.err_resumes == 1, "一旦 uc-error 不得再逐条重试到 target"
    assert st["ins"] == 1001 and st["stop"] == "uc-error"
    assert "Invalid instruction" in s.last_run_error


def test_run_clears_last_error_after_success():
    s, m = make_session()
    try:
        s.boot("cold")
        assert s.last_run_error is None
        st = s.run(5)
    finally:
        s.close()
    assert st["ins"] == 1005 and s.last_run_error is None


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


# ---- E49：close() 必须能让长 run 在分片边界返回并真正 join ----
class SlowMachine(FakeMachine):
    """每次 resume 慢一点，模拟「一条 resume 要跑很久」的真机器。"""

    def __init__(self, sleep=0.002, **kw):
        super().__init__(**kw)
        self.sleep = float(sleep)

    def resume(self, target):
        import time
        time.sleep(self.sleep)
        return super().resume(target)


def test_close_stops_a_long_run_and_joins_cleanly():
    """E49 修复：close() 置停止标志 ⇒ 长 run 在分片边界返回，工作线程真的 join 成功。

    修复前：run(10**9) 一条 resume 跑到底，close(timeout) 必然超时；
    解释器退出时释放 Uc 而工作线程还在 unicorn emu_start 里 → 0xC0000005（已用 minidump 复现）。
    """
    import time

    s, m = make_session(SlowMachine(sleep=0.002))
    s.boot("cold")
    out = {}

    def hot():
        try:
            out["state"] = s.run(10 ** 9)
        except BaseException as exc:      # 正常路径不该走到这里
            out["error"] = exc

    t = threading.Thread(target=hot, name="hot-runner")
    t.start()
    deadline = time.time() + 5.0
    while m.ins < 1000 + 100_000 and time.time() < deadline:   # 等它进到至少一个分片
        time.sleep(0.005)
    s.close(timeout=2.0)
    t.join(2.0)
    assert not s._thread.is_alive(), "close 之后工作线程必须已经退出"
    assert not t.is_alive(), "run 必须在分片边界返回"
    assert out.get("error") is None, out.get("error")
    assert out["state"]["ins"] < 10 ** 9, "run 应该是提前返回，而不是跑完 10 亿条"
    assert s.thread_alive_after_close is False


def test_close_records_flag_when_thread_cannot_stop():
    "若工作线程在一次不可分割的 resume 里（假机器 sleep 很久），close 要如实记录而不是假装成功。"
    import time

    s, _m = make_session(SlowMachine(sleep=0.5))
    s.boot("cold")
    out = {}

    def hot():
        out["state"] = s.run(10 ** 9)

    t = threading.Thread(target=hot, name="hot-runner-2")
    t.start()
    time.sleep(0.05)
    s.close(timeout=0.01)          # 故意比一次 resume 短
    assert s.thread_alive_after_close is True
    t.join(5.0)                    # 收尾：等它自然结束，避免留下线程


def test_atexit_guard_stops_live_sessions():
    """E49 兜底：脚本忘了 close() 时，解释器退出钩子会把活会话停掉并 join。"""
    import time

    s, m = make_session(SlowMachine(sleep=0.002))
    s.boot("cold")
    out = {}

    def hot():
        out["state"] = s.run(10 ** 9)

    t = threading.Thread(target=hot, name="hot-runner-3")
    t.start()
    time.sleep(0.05)
    sess._stop_live_sessions()          # 模拟 atexit：不等脚本自己 close
    t.join(3.0)
    assert not t.is_alive(), "退出钩子之后 run 必须返回"
    assert not s._thread.is_alive(), "退出钩子之后工作线程必须退出"
    assert out["state"]["ins"] < 10 ** 9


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
