# -*- coding: utf-8 -*-
"""InputBridge 的单测：用假 pad / 假会话，不需要固件。"""

import pytest

from k3ii.ui.input import BIT_TABLE, InputBridge, decode_status


class FakePad:
    def __init__(self, machine=None):
        self.machine = machine
        self.down = {}
        self.calls = []
        self.status_bytes = bytes([0xFF] * 13)

    def press(self, name, pressed=True):
        self.down[name] = bool(pressed)
        self.calls.append(("press", name, bool(pressed)))

    def pressed(self, name):
        return 1 if self.down.get(name) else 0

    def release_all(self):
        self.down.clear()
        self.calls.append(("release_all",))

    def status(self):
        return self.status_bytes

    def collapse(self, mode):
        self.calls.append(("collapse", mode))
        return {"mode": mode, "stopped_at": 0x0209CC50, "returned": False,
                "status": self.status_bytes, "bit": 1, "resource": 0x91}


class FakeSession:
    def __init__(self, machine="默认"):
        self._machine = object() if machine == "默认" else machine
        self.calls = 0
        self.boot_kind = "cold"

    def machine(self):
        return self._machine

    def call(self, fn, *args, **kwargs):
        self.calls += 1
        return fn(*args, **kwargs)


def bridge(machine="默认"):
    ses = FakeSession(machine)
    pad = FakePad()
    return InputBridge(ses, pad_factory=lambda m: pad), pad, ses


def test_press_and_pressed_now():
    br, pad, ses = bridge()
    r = br.press("AF", True)
    assert r == {"name": "AF", "pressed": True, "pressed_now": 1}
    assert ("press", "AF", True) in pad.calls
    assert ses.calls == 1


def test_press_unknown_key_raises():
    br, _pad, _ses = bridge()
    with pytest.raises(KeyError):
        br.press("NOPE")


def test_release_all():
    br, pad, _ses = bridge()
    r = br.release_all()
    assert sorted(r["released"]) == sorted(["AF", "S2", "S1", "KEY8F", "KEY90", "KEY91"])
    assert ("release_all",) in pad.calls


def test_status_decodes_bits():
    br, pad, _ses = bridge()
    buf = bytearray([0xFF] * 13)
    buf[5] = 0xFF & ~0x01          # AF 位清 0
    pad.status_bytes = bytes(buf)
    r = br.status()
    assert r["bits"]["AF"] == 0
    assert r["bits"]["S2"] == 1
    assert len(r["raw"]) == 13


def test_fold_returns_decoded_bits_and_counts():
    br, _pad, _ses = bridge()
    r = br.fold(2)
    assert r["mode"] == 2 and r["bit"] == 1
    assert isinstance(r["status"], list) and len(r["status"]) == 13
    assert set(r["bits"]) == {"AF", "S2", "S1", "KEY8F", "KEY90", "KEY91"}
    assert br.folds == 1


def test_tap_presses_folds_releases():
    br, pad, _ses = bridge()
    r = br.tap("KEY91", 2)
    assert r["name"] == "KEY91" and r["mode"] == 2
    assert br.presses == 2 and br.folds == 2
    kinds = [c[0] for c in pad.calls]
    assert kinds == ["press", "collapse", "press", "collapse"]


def test_pad_is_created_lazily_and_once():
    made = []
    ses = FakeSession()
    br = InputBridge(ses, pad_factory=lambda m: made.append(m) or FakePad());
    assert made == []
    br.status()
    br.status()
    assert len(made) == 1


def test_missing_machine_raises():
    ses = FakeSession(machine=None)
    br = InputBridge(ses, pad_factory=lambda m: FakePad())
    with pytest.raises(RuntimeError):
        br.status()


def test_keys_and_status_length():
    br, _pad, _ses = bridge()
    assert br.keys() == sorted(["AF", "S2", "S1", "KEY8F", "KEY90", "KEY91"])
    with pytest.raises(ValueError):
        decode_status(b"\x00" * 4)
    assert set(BIT_TABLE) == {"AF", "S2", "S1", "KEY8F", "KEY90", "KEY91"}

def test_fold_marks_dirty_and_ensure_clean_reboots():
    class BootSession(FakeSession):
        def __init__(self):
            FakeSession.__init__(self)
            self.boots = []

        def boot(self, kind="checkpoint"):
            self.boots.append(kind)
            self._machine = object()
            return {"ins": 0}

    ses = BootSession()
    pad = FakePad()
    br = InputBridge(ses, pad_factory=lambda m: pad)
    assert br.dirty is False
    br.fold(2)
    assert br.dirty is True
    rec = br.ensure_clean()
    assert rec == {"recovered": True}
    assert ses.boots == ["checkpoint"]
    assert br.dirty is False
    assert br.ensure_clean() == {"recovered": False}
    assert ses.boots == ["checkpoint"]      # 干净时不再重启


def test_tap_marks_dirty():
    br, _pad, _ses = bridge()
    br.tap("S1", 3)
    assert br.dirty is True
