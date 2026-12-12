# -*- coding: utf-8 -*-
"""ScreenSource 的单测：用假会话/假探针，不需要固件。"""

import pathlib

from k3ii.ui.screen import (FW_TEXT_STRIDE, LABEL_FW_TEXT, FirmwareFrameSource,
                            FirmwareTextSource, StatePanelSource, fw_text_page,
                            make_default_source, state_lines)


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

# ---- B2：固件字库渲染源（用假渲染器，不需要固件）----------------------
class FakeDrawer:
    def __init__(self):
        self.drawn = []
        self.saved = []

    def draw(self, text, col=0, line=0, lines=1, color=None, clear=True):
        self.drawn.append({"text": text, "col": col, "line": line,
                           "lines": lines, "color": color, "clear": clear})
        return b"\x00" * (FW_TEXT_STRIDE * 48 * lines * 4)

    def save_png(self, path, buf, stride=None, lines=1, bgra=False):
        self.saved.append(str(path))
        pathlib.Path(str(path)).write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 8)
        return str(path)


def test_fw_text_page_is_state_driven_and_fits_font_range():
    page = fw_text_page({"ticks": 11401, "ins": 1140200000})
    texts = [t for t, _c in page]
    assert "PENTAX K-3 II" == texts[0]
    assert any("11401" in t for t in texts)
    assert any("1140200000" in t for t in texts)
    for t in texts:
        assert len(t) <= FW_TEXT_STRIDE // 24, "超过一行可容纳的字符格：%r" % t
        assert all(0x20 <= ord(ch) <= 0x86 for ch in t), "有固件字库不支持的字符：%r" % t


def test_fw_text_page_handles_missing_state():
    texts = [t for t, _c in fw_text_page({})]
    assert len(texts) == 3
    assert all(isinstance(t, str) and t for t in texts)


def test_firmware_text_source_returns_labelled_image(tmp_path):
    drawer = FakeDrawer()
    ses = FakeSession(FakeMachine(), boot_kind="checkpoint")
    src = FirmwareTextSource(ses, tmp_path / "t.png", drawer_factory=lambda m: drawer)
    r = src.capture()
    assert r["kind"] == "image"
    assert r["note"] == LABEL_FW_TEXT
    assert "宿主触发" in r["note"], "B2 档必须写明是宿主触发，不许冒充自然调度"
    assert r["size"] == (FW_TEXT_STRIDE, 48 * 3)
    assert pathlib.Path(r["path"]).exists()
    assert src.captures == 1
    assert drawer.saved == [str(tmp_path / "t.png")]
    # 第一行清屏、其余行叠加
    assert drawer.drawn[0]["clear"] is True
    assert all(d["clear"] is False for d in drawer.drawn[1:])


def test_firmware_text_source_caches_drawer(tmp_path):
    made = []

    def factory(m):
        drawer = FakeDrawer()
        made.append(drawer)
        return drawer

    ses = FakeSession(FakeMachine(), boot_kind="checkpoint")
    src = FirmwareTextSource(ses, tmp_path / "t.png", drawer_factory=factory)
    src.capture()
    src.capture()
    assert len(made) == 1, "渲染器要缓存（FirmwareText 内部会挂常驻钩子）"
    assert len(made[0].saved) == 2


def test_firmware_text_source_without_machine(tmp_path):
    src = FirmwareTextSource(FakeSession(None), tmp_path / "t.png")
    r = src.capture()
    assert r["kind"] == "text"
    assert any("尚未启动" in ln for ln in r["lines"])

# ---- 自动刷新与「廉价源」标记 ----------------------------------------
def test_cheap_flags_mark_only_firmware_text_sources(tmp_path):
    "廉价源（可以自动刷新）只能来自固件字库渲染类；bring-up 出帧属于昂贵源。"
    from k3ii.ui.screen import (FirmwareFrameSource, FirmwareMenuSource,
                                FirmwareTextSource, ScreenSource, StatePanelSource)

    ses = FakeSession(FakeMachine(), boot_kind="checkpoint")
    assert ScreenSource.cheap is False
    assert StatePanelSource(ses).cheap is True
    assert FirmwareTextSource(ses, tmp_path / "a.png").cheap is True
    assert FirmwareMenuSource(ses, tmp_path / "b.png").cheap is True
    assert FirmwareFrameSource(ses, tmp_path / "c.png",
                              probe_factory=lambda m: FakeProbe()).cheap is False


def test_text_source_records_last_info(tmp_path):
    "last_info 让界面/测试能看到最近一次抓取时的真实状态（自动刷新靠它做观察）。"
    from k3ii.ui.screen import FirmwareMenuSource

    class Drawer:
        def draw(self, text, col=0, line=0, lines=1, color=None, bg=None, clear=True):
            # 帧缓存按「一行」取像素，所以必须返回一整行的字节数（stride*48*4）
            from k3ii.ui.fwmenu import MENU_STRIDE
            return b"\x00" * (MENU_STRIDE * 48 * lines * 4)

        def save_png(self, path, buf, lines=1):
            return str(path)

    ses = FakeSession(FakeMachine(), boot_kind="checkpoint")
    src = FirmwareMenuSource(ses, tmp_path / "m.png", drawer_factory=lambda m: Drawer())
    assert src.last_info == {}
    src.capture()
    assert src.last_info.get("ticks") == 7
    assert src.last_info.get("choice")


def test_state_lines_shows_firmware_key_byte_as_hex():
    from k3ii.ui.screen import state_lines
    lines = state_lines({"ins": 10, "key_byte5": 0xEF, "fw_tick": 5740})
    joined = "\n".join(lines)
    assert "0xEF" in joined and "全松 0xFF" in joined
    assert "5740" in joined and "10" in joined

# ---- 界面上的常驻标注（诚实边界必须写死在界面里）--------------------
def test_each_source_carries_a_honesty_caption():
    from k3ii.ui.screen import (FirmwareFrameSource, FirmwareMenuSource,
                                FirmwareTextSource, StatePanelSource)

    menu = FirmwareMenuSource.caption
    assert "非自然调度" in menu and "排版与触发宿主" in menu, menu
    assert "固件字库渲染" in menu

    text = FirmwareTextSource.caption
    assert "宿主触发" in text and "非自然调度" in text

    frame = FirmwareFrameSource.caption
    assert "宿主触发" in frame and "非自然调度" in frame

    panel = StatePanelSource.caption
    assert "不是固件画面" in panel
