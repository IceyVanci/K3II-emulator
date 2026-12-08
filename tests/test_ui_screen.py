# -*- coding: utf-8 -*-
"""ScreenSource 的单测：用假会话/假探针，不需要固件。"""

import pathlib

from k3ii.ui.screen import (FirmwareFrameSource, StatePanelSource, make_default_source,
                            state_lines)


class FakeConsole:
    def get_text(self):
        return "Root\r\n"


class FakeRouter:
    def __init__(self):
        self.devices = [FakeConsole()]


class FakeMachine:
    def __init__(self):
        self.ins = 1234
        self.timer_ticks = 7
        self._stop_reason = "idle-wfi"
        self.router = FakeRouter()


class FakeSession:
    def __init__(self, machine=None, boot_kind="cold"):
        self._machine = machine
        self.boot_kind = boot_kind
        self.calls = 0

    def machine(self):
        return self._machine

    def call(self, fn, *args, **kwargs):
        self.calls += 1
        return fn(*args, **kwargs)


class FakeProbe:
    def __init__(self, result=None):
        self.result = result if result is not None else {"ok": True, "frames": 1,"commits": 1}
        self.bring_ups = 0
        self.rendered = []

    def bring_up(self, *a, **kw):
        self.bring_ups += 1
        return self.result

    def render_png(self, path, index=0, scale=2):
        self.rendered.append((str(path), scale))
        pathlib.Path(str(path)).write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 8)
        return (16, 8)


def test_state_panel_reports_real_state_not_fake_pixels():
    ses = FakeSession(FakeMachine());
    src = StatePanelSource(ses)
    r = src.capture()
    assert r["kind"] == "text"
    joined = "\n".join(r["lines"])
    assert "指令数" in joined and "1234" in joined
    assert "固件尚未绘制" in joined          # 必须显著标注，不许假装是画面
    assert r["info"]["ticks"] == 7


def test_state_panel_without_machine():
    src = StatePanelSource(FakeSession(None))
    r = src.capture()
    assert r["kind"] == "text"
    assert any("尚未启动" in ln for ln in r["lines"])


def test_state_lines_is_pure_and_escapes_console():
    lines = state_lines({"ins": 5, "console": "a\rb\nc"})
    assert any("5" in ln for ln in lines)
    assert any("a\\rb\\nc" in ln for ln in lines)
    assert StatePanelSource  # 引用一下，避免 lint 误删


def test_firmware_frame_source_returns_image(tmp_path):
    probe = FakeProbe()
    ses = FakeSession(FakeMachine(), boot_kind="checkpoint")
    src = FirmwareFrameSource(ses, tmp_path / "f.png", probe_factory=lambda m: probe, scale=2)
    r = src.capture()
    assert r["kind"] == "image"
    assert r["size"] == (16, 8)
    assert pathlib.Path(r["path"]).exists()
    assert probe.rendered == [(str(tmp_path / "f.png"), 2)]
    assert src.captures == 1


def test_firmware_frame_falls_back_when_no_frame(tmp_path):
    probe = FakeProbe({"ok": False, "reason": "pump-not-reached", "frames": 0})
    ses = FakeSession(FakeMachine(), boot_kind="checkpoint")
    src = FirmwareFrameSource(ses, tmp_path / "f.png", probe_factory=lambda m: probe)
    r = src.capture()
    assert r["kind"] == "text"
    assert any("pump-not-reached" in ln for ln in r["lines"])
    assert src.captures == 0


def test_probe_is_cached_across_captures(tmp_path):
    made = []
    def factory(m):
        p = FakeProbe()
        made.append(p)
        return p
    ses = FakeSession(FakeMachine(), boot_kind="checkpoint")
    src = FirmwareFrameSource(ses, tmp_path / "f.png", probe_factory=factory)
    src.capture(); src.capture()
    assert len(made) == 1 and made[0].bring_ups == 2


def test_make_default_source_picks_by_checkpoint(tmp_path):
    ses = FakeSession(FakeMachine())
    a = make_default_source(ses, tmp_path / "x.png", have_checkpoint=True,
                            probe_factory=lambda m: FakeProbe())
    b = make_default_source(ses, tmp_path / "x.png", have_checkpoint=False)
    assert isinstance(a, FirmwareFrameSource)
    assert isinstance(b, StatePanelSource)
