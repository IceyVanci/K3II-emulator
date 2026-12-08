# -*- coding: utf-8 -*-
"""固件字库菜单页（k3ii/ui/fwmenu.py + screen.FirmwareMenuSource）的单测。

用假渲染器：本文件不需要模拟器，因此不依赖检查点。
"""

import pathlib

from k3ii.ui.fwmenu import (DEFAULT_ITEMS, DEFAULT_TITLE, LABEL_MENU, MENU_LINES,
                            MENU_STRIDE, MenuModel, render_page, truncate_to_width)
from k3ii.ui.screen import FirmwareMenuSource


class FakeDrawer:
    def __init__(self):
        self.drawn = []
        self.saved = []

    def draw(self, text, col=0, line=0, lines=1, color=None, bg=None, clear=True):
        self.drawn.append({"text": text, "line": line, "lines": lines,
                           "color": color, "bg": bg, "clear": clear})
        return b"\x00" * (MENU_STRIDE * 48 * lines * 4)

    def save_png(self, path, buf, stride=None, lines=1, bgra=False):
        self.saved.append(str(path))
        pathlib.Path(str(path)).write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 8)
        return str(path)


class FakeMachine:
    def __init__(self):
        self.ins = 4242
        self.timer_ticks = 99
        self._stop_reason = "idle-wfi"
        self.router = type("R", (), {"devices": []})()


class FakeSession:
    def __init__(self, machine=None, boot_kind="checkpoint"):
        self._machine = machine
        self.boot_kind = boot_kind

    def machine(self):
        return self._machine

    def call(self, fn, *a, **kw):
        return fn(*a, **kw)


# ---- 模型 ---------------------------------------------------------
def test_menu_model_defaults():
    m = MenuModel()
    assert m.title == DEFAULT_TITLE
    assert list(m.items) == list(DEFAULT_ITEMS)
    assert m.selected == 0 and m.choose() == DEFAULT_ITEMS[0]


def test_menu_model_move_wraps_both_ways():
    m = MenuModel(items=("A", "B", "C"))
    assert m.move(1) == 1 and m.choose() == "B"
    assert m.move(1) == 2
    assert m.move(1) == 0, "向下越过末项应回到第一项"
    assert m.move(-1) == 2, "向上越过首项应回到末项"


def test_menu_model_rejects_empty_items():
    try:
        MenuModel(items=())
    except ValueError as exc:
        assert "至少要有一个条目" in str(exc)
    else:
        raise AssertionError("空条目应当报错")


def test_page_has_title_and_inverted_selection():
    m = MenuModel(items=("A", "B"))
    rows = m.page()
    assert rows[0][0] == DEFAULT_TITLE and rows[0][3] is False
    # 选中项是反显（白底黑字），非选中项是灰字黑底
    assert rows[1][1] == "black" and rows[1][2] == "white" and rows[1][3] is True
    assert rows[2][1] == "grey" and rows[2][2] == "black" and rows[2][3] is False


def test_page_hint_appended():
    rows = MenuModel().page(hint="TICK 1")
    assert rows[-1][0] == "TICK 1"


def test_page_height_matches_lines():
    from k3ii.ui.fwmenu import page_height

    assert page_height(MENU_LINES) == 48 * MENU_LINES


def test_truncate_to_width():
    assert truncate_to_width("A" * 40) == "A" * (MENU_STRIDE // 24)
    assert truncate_to_width("MENU") == "MENU"


# ---- 渲染 ---------------------------------------------------------
def test_render_page_uses_firmware_palette_per_row():
    drawer = FakeDrawer()
    buf, rows = render_page(drawer, MenuModel(items=("A", "B")))
    assert buf is not None and len(buf) == MENU_STRIDE * 48 * len(rows) * 4
    assert drawer.drawn[0]["clear"] is True, "第一行负责清屏"
    assert all(d["clear"] is False for d in drawer.drawn[1:])
    from k3ii.host import fwtext as FT

    # 第 0 行是标题，第 1 行是选中项（黑字白底反显），第 2 行是未选中项（浅灰字黑底）
    assert drawer.drawn[0]["color"] == FT.CYAN
    sel = drawer.drawn[1]
    assert sel["color"] == FT.BLACK and sel["bg"] == FT.WHITE
    unsel = drawer.drawn[2]
    assert unsel["color"] == FT.LIGHT_GREY and unsel["bg"] == FT.BLACK


def test_render_page_refuses_to_overflow_rows():
    model = MenuModel(items=("A", "B", "C", "D", "E", "F"))
    try:
        render_page(FakeDrawer(), model, lines=5)
    except ValueError as exc:
        assert "装不下" in str(exc)
    else:
        raise AssertionError("条目超出页高应当报错，而不是画到缓冲外")


# ---- 屏幕源 -------------------------------------------------------
def test_menu_source_returns_labelled_image(tmp_path):
    drawer = FakeDrawer()
    src = FirmwareMenuSource(FakeSession(FakeMachine()), tmp_path / "m.png",
                            drawer_factory=lambda m: drawer)
    r = src.capture()
    assert r["kind"] == "image"
    assert r["note"] == LABEL_MENU
    assert "非自然调度" in r["note"], "必须写明不是自然调度"
    assert r["size"] == (MENU_STRIDE, 48 * (len(DEFAULT_ITEMS) + 2)), "标题 + 条目 + 提示行"
    assert pathlib.Path(r["path"]).exists()
    assert r["info"]["selected"] == 0
    assert r["info"]["choice"] == DEFAULT_ITEMS[0]


def test_menu_source_key_mapping_moves_selection(tmp_path):
    drawer = FakeDrawer()
    src = FirmwareMenuSource(FakeSession(FakeMachine()), tmp_path / "m.png",
                            drawer_factory=lambda m: drawer)
    assert src.handle_key("S1") is False, "未映射的键不动页面"
    assert src.handle_key("KEY91") is True
    assert src.model.selected == 1
    r = src.capture()
    assert r["info"]["choice"] == DEFAULT_ITEMS[1]
    assert src.handle_key("KEY90") is True
    assert src.model.selected == 0
    assert src.keys == 2


def test_menu_source_without_machine(tmp_path):
    src = FirmwareMenuSource(FakeSession(None), tmp_path / "m.png")
    r = src.capture()
    assert r["kind"] == "text"
    assert any("尚未启动" in ln for ln in r["lines"])

# ---- 出处（provenance）------------------------------------------------
def test_default_items_come_from_firmware_string_table():
    "菜单条目必须是固件文本库里真实存在的字符串，并给出镜像地址（不许自己编）。"
    from k3ii.ui.fwmenu import DEFAULT_ITEMS, FIRMWARE_STRING_SOURCES

    for item in DEFAULT_ITEMS:
        assert item in FIRMWARE_STRING_SOURCES, "条目 %r 没有出处" % item
        addr = FIRMWARE_STRING_SOURCES[item]
        assert addr.startswith("0x") and len(addr) == 10, addr


def test_default_items_fit_one_line():
    from k3ii.ui.fwmenu import DEFAULT_ITEMS, truncate_to_width

    for item in DEFAULT_ITEMS:
        assert truncate_to_width(item) == item, "条目 %r 会被截断" % item
