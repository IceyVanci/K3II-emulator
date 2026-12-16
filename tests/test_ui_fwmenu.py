# -*- coding: utf-8 -*-
"""固件字库菜单页（k3ii/ui/fwmenu.py + screen.FirmwareMenuSource）的单测。

用假渲染器：本文件不需要模拟器，因此不依赖检查点。
"""

import pathlib

from k3ii.ui.fwmenu import (BREADCRUMB_CELLS, BREADCRUMB_FOLD, DEFAULT_ITEMS,
                            DEFAULT_TITLE, FIRMWARE_STRING_SOURCES, LABEL_MENU,
                            MENU_LINES, MENU_STRIDE, SUBMENU_ITEMS, MenuModel,
                            MenuPage, MenuStack, default_stack, render_page,
                            truncate_to_width)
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
    # m46：旧绑定（KEY90 上移 / KEY91 下移 / S1 进入 / S2 返回）已删；导航改用四向键 4WU/4WD。
    assert src.handle_key("S1") is False, "快门半按不是菜单上下键（m46 正名后旧绑定已删）"
    assert src.handle_key("KEY91") is False, "0x21 仍未定名，不参与菜单导航"
    assert src.handle_key("4WD") is True, "4WD 下移"
    assert src.model.selected == 1
    r = src.capture()
    assert r["info"]["choice"] == DEFAULT_ITEMS[1]
    assert src.handle_key("4WU") is True, "4WU 上移"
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

# ---- 页面栈（二级菜单）------------------------------------------------
def _walk_pages(page):
    "递归遍历一页及其所有子页（纯测试用，不碰渲染）。"
    yield page
    for child in getattr(page, "children", {}).values():
        for sub in _walk_pages(child):
            yield sub


def test_menu_page_child_lookup_by_item_text():
    sub = MenuPage("SHARPNESS", ("CANCEL",))
    page = MenuPage("DISPLAY", ("SHARPNESS", "SATURATION"),
                    children={"SHARPNESS": sub})
    assert page.has_child() is True and page.child() is sub
    page.move(1)
    assert page.has_child() is False, "SATURATION 没有子页"
    assert page.child() is None, "没子页就返回 None，不猜"


def test_menu_page_rejects_child_outside_items():
    try:
        MenuPage("DISPLAY", ("SHARPNESS",), children={"SATURATION": MenuPage("SAT")})
    except ValueError as exc:
        assert "不在本页条目里" in str(exc)
    else:
        raise AssertionError("子页的键必须是本页真实条目")


def test_stack_starts_at_root():
    stack = MenuStack()
    assert stack.depth == 1
    assert stack.current().title == DEFAULT_TITLE
    assert stack.path() == (DEFAULT_TITLE,) and stack.path_text() == DEFAULT_TITLE


def test_stack_push_pop_helpers():
    stack = MenuStack()
    stack.push(MenuPage("SUB", ("CANCEL",)))
    assert stack.depth == 2 and stack.current().title == "SUB"
    assert stack.pop() is True and stack.depth == 1
    assert stack.pop() is False, "根页再 pop 不崩、也不变"


def test_stack_enter_and_back_change_depth():
    # 不写死具体文案：根页第一项必须有子页（这条由 test_ui_fwstrings 的 root_items 测试保证）
    stack = default_stack()
    first = DEFAULT_ITEMS[0]
    assert stack.enter() is True, "%r 有子页" % first
    assert stack.depth == 2 and stack.current().title == first
    assert stack.back() is True
    assert stack.depth == 1 and stack.current().title == DEFAULT_TITLE


def test_stack_enter_without_child_returns_false():
    stack = MenuStack(MenuPage("DISPLAY", ("SATURATION",)))
    assert stack.enter() is False
    assert stack.depth == 1, "没子页不能凭空多一层"


def test_stack_back_at_root_is_noop():
    stack = default_stack()
    stack.move(1)
    before = stack.choose()
    assert stack.back() is False
    assert stack.depth == 1 and stack.choose() == before, "根页返回不动选中项"


def test_stack_keeps_selection_per_page():
    sub = MenuPage("SHARPNESS", ("CANCEL", "ENTER"))
    root = MenuPage("DISPLAY", ("SHARPNESS", "SATURATION"),
                    children={"SHARPNESS": sub})
    stack = MenuStack(root)
    assert stack.enter() is True
    stack.move(1)
    assert stack.choose() == "ENTER", "子页自己的选中项"
    assert stack.back() is True
    assert stack.selected == 0 and stack.choose() == "SHARPNESS", \
        "返回上级后根页的选中项不被子页冲掉"


# ---- 面包屑（标题行 16 格）--------------------------------------------
def test_breadcrumb_fits_sixteen_cells():
    stack = default_stack()
    assert stack.breadcrumb() == DEFAULT_TITLE
    assert stack.enter() is True
    crumb = stack.breadcrumb()
    assert len(crumb) <= BREADCRUMB_CELLS, "标题行只有 16 格，不能画出去"
    assert DEFAULT_ITEMS[0] in crumb, "当前页必须一眼看出来"
    assert stack.path_text() == "%s > %s" % (DEFAULT_TITLE, DEFAULT_ITEMS[0]), \
        "完整路径保留给信息栏"


def test_breadcrumb_short_path_keeps_separator():
    stack = MenuStack(MenuPage("DISPLAY", ("SHARP",),
                               children={"SHARP": MenuPage("SHARP", ("CANCEL",))}))
    stack.enter()
    assert stack.path_text() == "DISPLAY > SHARP"          # 15 格，装得下
    assert stack.breadcrumb() == "DISPLAY > SHARP", "装得下就不折叠"


def test_breadcrumb_folds_head_on_third_level():
    deepest = MenuPage("Brightness", ("CANCEL",))
    mid = MenuPage("SHARPNESS", ("Brightness",), children={"Brightness": deepest})
    stack = MenuStack(MenuPage("DISPLAY", ("SHARPNESS",), children={"SHARPNESS": mid}))
    stack.enter()
    stack.enter()
    assert stack.depth == 3
    crumb = stack.breadcrumb()
    assert len(crumb) <= BREADCRUMB_CELLS
    assert crumb.startswith(BREADCRUMB_FOLD), "上层折叠成 .."
    assert crumb.endswith("Brightness"), "当前页完整保留"


def test_breadcrumb_truncates_overlong_deepest_title():
    title = "X" * 40
    stack = MenuStack(MenuPage("DISPLAY", (title,),
                               children={title: MenuPage(title, ("CANCEL",))}))
    stack.enter()
    crumb = stack.breadcrumb()
    assert len(crumb) <= BREADCRUMB_CELLS
    assert crumb.startswith(BREADCRUMB_FOLD) and crumb.endswith("X" * 5)


def test_stack_page_title_is_breadcrumb():
    stack = default_stack()
    assert stack.page(hint="TICK 1")[0][0] == DEFAULT_TITLE
    assert stack.enter() is True
    rows = stack.page(hint="TICK 1")
    assert rows[0][0] == stack.breadcrumb() and DEFAULT_ITEMS[0] in rows[0][0]
    assert rows[0][1] == "cyan", "标题行仍是固件的青色"
    assert rows[1][0] == SUBMENU_ITEMS[DEFAULT_ITEMS[0]][0]


# ---- 子页条目的出处（provenance）--------------------------------------
def test_every_page_item_comes_from_firmware_string_table():
    "子页条目同样只能用固件文本库里的真实字符串，并给出镜像地址。"
    stack = default_stack()
    seen = 0
    for page in _walk_pages(stack.current()):
        for item in page.items:
            assert item in FIRMWARE_STRING_SOURCES, "条目 %r 没有出处" % item
            addr = FIRMWARE_STRING_SOURCES[item]
            assert addr.startswith("0x") and len(addr) == 10, addr
            assert truncate_to_width(item) == item, "条目 %r 会被截断" % item
            seen += 1
    assert seen == len(DEFAULT_ITEMS) + sum(len(v) for v in SUBMENU_ITEMS.values())


# ---- 屏幕源：S1/S2 契约与渲染次数 --------------------------------------
def _menu_source(tmp_path, model=None):
    drawer = FakeDrawer()
    src = FirmwareMenuSource(FakeSession(FakeMachine()), tmp_path / "m.png",
                             model=model, drawer_factory=lambda m: drawer)
    return src, drawer


def test_menu_source_4wok_enters_submenu_and_menu_returns(tmp_path):
    stack = default_stack()
    src, _drawer = _menu_source(tmp_path, stack)
    assert src.handle_key("4WOK") is True, "4WOK（OK）进入选中项子页"
    assert stack.depth == 2
    r = src.capture()
    assert r["info"]["depth"] == 2
    assert r["info"]["path"] == "%s > %s" % (DEFAULT_TITLE, DEFAULT_ITEMS[0])
    assert r["info"]["choice"] == SUBMENU_ITEMS[DEFAULT_ITEMS[0]][0]
    assert src.handle_key("KEY90") is True, "MENU 在菜单中返回上一级（手册 p.11）"
    assert stack.depth == 1
    assert src.handle_key("KEY90") is False, "根页再按 MENU：演示里没有更上一屏 → 不动作，不崩"
    assert stack.depth == 1
    assert src.handle_key("S1") is False and src.handle_key("S2") is False


def test_menu_source_ok_and_menu_without_stack_return_false(tmp_path):
    src, _drawer = _menu_source(tmp_path)          # 默认是普通 MenuModel
    assert src.handle_key("4WOK") is False, "没有页面栈 → 不假装能进入子页"
    assert src.handle_key("KEY90") is False, "没有页面栈 → 不存在返回上级"
    assert src.handle_key("S1") is False
    assert src.handle_key("S2") is False
    assert src.keys == 0, "页面没变就不计按键"


def test_menu_source_render_calls_follow_page_size(tmp_path):
    """R06 帧缓存 + R4 字形缓存之后：行数由帧缓存决定，像素仍由固件逐字画。

    2026-12-13 19:2x 改：字形缓存接进 `PageFrameCache.glyph_cache` 后，
    "行" 这一级的记账在 `last_info["drawn_rows"]/["cached_rows"]`，
    而 `drawer.draw` 变成**逐字**调用（每个 (字符,前景,背景) 一次，命中后 0 次）。
    所以这里断言的是：① 行级记账正确；② 固件确实被调到（逐字、lines=1）；
    ③ 子页面包屑的每个字符都被画过。
    """
    stack = default_stack()
    src, drawer = _menu_source(tmp_path, stack)
    src.capture()
    root_rows = 1 + len(DEFAULT_ITEMS) + 1        # 标题 + 条目 + 提示行
    assert src.last_info["drawn_rows"] == root_rows and src.last_info["cached_rows"] == 0, \
        "首帧每一行都要重画（行级记账）"
    calls = list(drawer.drawn)
    assert calls and all(d["lines"] == 1 for d in calls), "缓存按行取像素，每次只画一行"
    # 冷行有两种策略（逐字画 / 整行画一次再收割），两种都会让"这一行里的每个字"出现在调用里
    drawn_chars = {ch for d in calls for ch in d["text"]}
    assert len(drawn_chars) > 0, "首帧必须真的调用固件画东西"
    # 字形缓存真的挂上了（首帧必有未命中 = 真的调了固件）
    assert src.last_info.get("glyph_misses", 0) > 0, "首帧应有字形未命中（= 固件被调用）"

    assert src.handle_key("4WOK") is True
    src.capture()
    sub_rows = 1 + len(SUBMENU_ITEMS[DEFAULT_ITEMS[0]]) + 1
    assert src.last_info["drawn_rows"] == sub_rows, "换页后按新页行数重画"
    assert src.last_info["cached_rows"] == 0, "换页不能命中行缓存"
    drawn_chars_all = {ch for d in drawer.drawn for ch in d["text"]}
    assert set(stack.breadcrumb()) <= drawn_chars_all, "子页面包屑的每个字符都要被画过"


def test_key_semantics_are_marked_as_inferred():
    "四向/MENU 接宿主演示菜单仍是推断，必须写在模块里，防止被当成已验证的真机行为。"
    from k3ii.ui import fwmenu

    assert "推测" in fwmenu.KEY_SEMANTICS_NOTE
    assert "未验证" in fwmenu.KEY_SEMANTICS_NOTE
    assert "手册" in fwmenu.KEY_SEMANTICS_NOTE
    assert "推测" in fwmenu.__doc__ and "未验证" in fwmenu.__doc__
    assert "推测" in FirmwareMenuSource.handle_key.__doc__
    assert "4WU" in FirmwareMenuSource.handle_key.__doc__
    assert "手册" in FirmwareMenuSource.handle_key.__doc__

