# -*- coding: utf-8 -*-
"""字形缓存（k3ii/ui/glyph_cache.py）的单测：用假渲染器，不需要模拟器。

覆盖计划 §7.5 H5 的验收：
  * 缓存命中与现画**逐字节相同**（同一页"100% 命中" vs "0% 命中"两条路径对比）；
  * hits / misses / draws 计数；
  * 不同前景色/背景色不串味、不同字符不串味；
  * blit 的落点遵守固件列语义 x=24*(col+1)、行高 48、左边留一格；
  * 固件回调 firmware_render_cb：把 drawer.draw 的单字临时缓冲裁成 24×48 单元
    （含"左边距一格不能混进来"），并且缓存命中后不再调 draw。
"""

import pytest

from k3ii.ui.glyph_cache import (BPP, CELL_H, CELL_W, PALETTE_NAMES, GlyphCache,
                                 col_x, crop_cell, firmware_render_cb)

CELL_BYTES = CELL_W * CELL_H * BPP
STRIDE = 384          # 与 fwmenu.MENU_STRIDE 一致：16 格，实际用 15 格（1 基列语义）


class FakeRender:
    """假固件渲染器：像素内容由 (字符, 前景, 背景) 唯一决定，并记录每次调用。"""

    def __init__(self):
        self.calls = []

    def __call__(self, ch, fg, bg):
        self.calls.append((ch, fg, bg))
        word = 0xFE000000 | (ord(ch) << 16) | ((int(fg) & 0xFF) << 8) | (int(bg) & 0xFF)
        return word.to_bytes(4, "little") * (CELL_W * CELL_H)


def make(**kw):
    r = FakeRender()
    kw.setdefault("stride", STRIDE)
    return GlyphCache(render_cb=r, **kw), r


def build_page(cache, rows, stride=STRIDE):
    "用字形缓存拼一页（每行一个 blit_text）。"
    page = bytearray(stride * CELL_H * len(rows) * BPP)
    for i, (text, fg, bg) in enumerate(rows):
        cache.blit_text(page, 0, i, text, fg, bg, stride=stride)
    return page


def build_page_direct(render, rows, stride=STRIDE):
    "0% 命中：完全不走缓存，逐格直接渲染再手工拼接（对照基准）。"
    page = bytearray(stride * CELL_H * len(rows) * BPP)
    for i, (text, fg, bg) in enumerate(rows):
        for c, ch in enumerate(text):
            cell = render(ch, fg, bg)
            x, y0 = col_x(c), CELL_H * i
            for yy in range(CELL_H):
                o = ((y0 + yy) * stride + x) * BPP
                page[o:o + CELL_W * BPP] = cell[yy * CELL_W * BPP:(yy + 1) * CELL_W * BPP]
    return page


ROWS = [
    ("PENTAX K-3 II", 6, 0),       # 标题：青字黑底
    ("Date Format", 10, 0),        # 灰字黑底
    ("World Time", 10, 0),
    ("Composite Mode", 0, 7),      # 选中反显：黑字白底
    ("Text Size", 10, 0),
]


# ---- 1) 形状与首次未命中 ---------------------------------------------
def test_first_render_is_a_miss_and_has_cell_shape():
    cache, render = make()
    cell = cache.render_char("A", 7, 0)
    assert len(cell) == CELL_BYTES == 24 * 48 * 4
    assert render.calls == [("A", 7, 0)], "首次必须调一次渲染（= 固件画一次）"
    st = cache.stats()
    assert (st["hits"], st["misses"], st["draws"]) == (0, 1, 1)
    assert st["entries"] == 1


# ---- 2) 必须项：缓存命中与现画逐字节相同 ------------------------------
def test_cache_hit_is_byte_identical_to_fresh_draw():
    cache, render = make()
    first = cache.render_char("A", 7, 0)          # 现画
    again = cache.render_char("A", 7, 0)          # 命中
    fresh = FakeRender()("A", 7, 0)               # 另一个渲染器当场画
    assert again == first, "命中必须与首次现画逐字节相同"
    assert again == fresh, "命中结果也必须等于独立现画的结果（不是缓存里的近似）"
    assert render.calls == [("A", 7, 0)], "命中不能再调渲染"


# ---- 3) 必须项：hits / misses 计数正确 --------------------------------
def test_stats_count_hits_misses_and_draws():
    cache, render = make()
    cache.render_char("A", 7, 0)      # miss
    cache.render_char("A", 7, 0)      # hit
    cache.render_char("B", 7, 0)      # miss
    cache.render_char("A", 7, 0)      # hit
    cache.render_char("A", 0, 7)      # miss（配色不同）
    st = cache.stats()
    assert st["hits"] == 2
    assert st["misses"] == 3
    assert st["draws"] == 3 == len(render.calls)
    assert st["entries"] == 3
    assert st["hit_rate"] == pytest.approx(2 / 5)


# ---- 4) 必须项：不同 fg/bg 不串味 ------------------------------------
def test_same_char_with_different_colours_is_not_shared():
    cache, render = make()
    a = cache.render_char("A", 7, 0)          # 白字黑底
    b = cache.render_char("A", 0, 7)          # 黑字白底（反显）
    c = cache.render_char("A", 3, 0)          # 黄字黑底
    assert len({a, b, c}) == 3, "同一字符换配色必须是三张不同的位图"
    assert render.calls == [("A", 7, 0), ("A", 0, 7), ("A", 3, 0)]
    assert cache.stats()["misses"] == 3
    # 再取一次三张都要命中
    for ch, fg, bg in (("A", 7, 0), ("A", 0, 7), ("A", 3, 0)):
        cache.render_char(ch, fg, bg)
    assert cache.stats()["hits"] == 3 and len(render.calls) == 3


# ---- 5) 必须项：不同字符不串味 --------------------------------------
def test_different_chars_are_not_shared():
    cache, render = make()
    a = cache.render_char("A", 7, 0)
    b = cache.render_char("B", 7, 0)
    lower = cache.render_char("a", 7, 0)      # 字库有独立小写字形
    assert len({a, b, lower}) == 3
    assert len(render.calls) == 3
    assert cache.render_char("A", 7, 0) == a
    assert cache.stats()["hits"] == 1 and cache.stats()["misses"] == 3


# ---- 6) blit 的落点：固件列语义 x=24*(col+1) -------------------------
def test_blit_uses_firmware_column_origin_and_48px_rows():
    cache, _ = make()
    row = 2
    page = bytearray(STRIDE * CELL_H * 3 * BPP)
    n = cache.blit(page, col_x(1), CELL_H * row, "A", 7, 0)
    assert n == CELL_W * CELL_H == 1152
    cell = cache.render_char("A", 7, 0)
    x, y0 = 48, CELL_H * row            # col=1 -> 48；line=2 -> 96
    for yy in range(CELL_H):
        o = ((y0 + yy) * STRIDE + x) * BPP
        assert page[o:o + CELL_W * BPP] == cell[yy * CELL_W * BPP:(yy + 1) * CELL_W * BPP]
    # 左边留一格（col=0 的墨迹才从 x=24 起）：x=0..47 这一行区间必须还是空的
    assert page[(y0 + 10) * STRIDE * BPP:(y0 + 10) * STRIDE * BPP + 48 * BPP] == bytes(48 * BPP)
    # 单元格右侧紧邻（x=72）必须为空（没有被画宽）
    assert page[((y0 + 10) * STRIDE + 72) * BPP:((y0 + 10) * STRIDE + 72) * BPP + 4] == b"\x00\x00\x00\x00"
    assert col_x(0) == 24 and col_x(14) == 360, "15 格应刚好占满 384 px"


def test_blit_text_matches_char_by_char_blits():
    cache, _ = make()
    text, fg, bg = "Date Format", 10, 0
    by_text = bytearray(STRIDE * CELL_H * 2 * BPP)
    cache.blit_text(by_text, 0, 0, text, fg, bg, stride=STRIDE)
    by_char = bytearray(STRIDE * CELL_H * 2 * BPP)
    for i, ch in enumerate(text):
        cache.blit(by_char, col_x(i), 0, ch, fg, bg, stride=STRIDE)
    assert by_text == by_char


# ---- 7) 计划 §7.5 的验收：100% 命中与 0% 命中输出相同 ----------------
def test_fully_cached_page_equals_zero_hit_page():
    cache, render = make()
    first = build_page(cache, ROWS)              # 第一次：至少每个唯一组合 miss 一次
    cells = sum(len(t) for t, _, _ in ROWS)
    misses_after_first = cache.stats()["misses"]
    hits_after_first = cache.stats()["hits"]
    second = build_page(cache, ROWS)             # 第二次：每一格都必须命中
    st = cache.stats()
    assert st["misses"] == misses_after_first, "第二次渲染不应该再有未命中"
    assert st["hits"] == hits_after_first + cells, "第二次渲染的每一格都要命中"
    assert len(render.calls) == misses_after_first
    direct = build_page_direct(FakeRender(), ROWS)   # 0% 命中
    assert first == direct, "首次（全未命中）也必须与现画逐字节相同"
    assert second == direct, "全命中拼出来的页必须与现画逐字节相同"
    assert len(direct) == STRIDE * CELL_H * len(ROWS) * BPP


# ---- 8) 固件回调：单字临时缓冲裁成 24×48 单元 ------------------------
class FakeFirmwareDrawer:
    """模仿 fwtext.FirmwareText.draw 的公开契约：stride 像素宽 × CELL_H 高的 32bpp 缓冲；
    固件列参数 1 基 ⇒ col=0 的单字墨迹在 x=24..47，x=0..23 是固件留的左边距（不填）。"""

    LEFT_SENTINEL = 0xDEADBEEF

    def __init__(self, cells=4):
        self.stride = CELL_W * cells
        self.calls = []

    def draw(self, text, col=0, line=0, lines=1, stride=None, color=7, bg=0, clear=True):
        assert len(text) == 1, "字形分支一次只画一个字"
        stride = self.stride if stride is None else int(stride)
        self.calls.append(dict(text=text, col=col, line=line, lines=lines, stride=stride,
                               color=color, bg=bg, clear=clear))
        buf = bytearray(stride * CELL_H * lines * BPP)
        mark = self.LEFT_SENTINEL.to_bytes(4, "little")
        word = (0xFE000000 | (ord(text[0]) << 16) | ((int(color) & 0xFF) << 8)
                | (int(bg) & 0xFF)).to_bytes(4, "little")
        for y in range(CELL_H * lines):
            left = y * stride * BPP
            buf[left:left + CELL_W * BPP] = mark * CELL_W       # 左边距一格：不该被裁进来
            o = (y * stride + CELL_W) * BPP
            buf[o:o + CELL_W * BPP] = word * CELL_W             # 第 0 格 = x 24..47
        return bytes(buf)


def test_firmware_callback_crops_the_24x48_cell():
    drawer = FakeFirmwareDrawer()
    cb = firmware_render_cb(drawer)
    cell = cb("A", 7, 0)
    assert len(cell) == CELL_BYTES
    word = (0xFE000000 | (ord("A") << 16) | (7 << 8)).to_bytes(4, "little")
    assert cell == word * (CELL_W * CELL_H), "裁出来的应该是 x=24..47 那一格"
    mark = FakeFirmwareDrawer.LEFT_SENTINEL.to_bytes(4, "little")
    assert mark not in cell, "左边距（x=0..23）不能混进字形位图"
    call = drawer.calls[0]
    assert (call["text"], call["col"], call["line"], call["lines"]) == ("A", 0, 0, 1)
    assert call["clear"] is True, "临时缓冲必须每次清零，否则上一次的像素会残留"
    assert call["stride"] == CELL_W * 4 and call["stride"] >= 3 * CELL_W
    assert (call["color"], call["bg"]) == (7, 0)


def test_with_drawer_caches_firmware_draws():
    drawer = FakeFirmwareDrawer()
    cache = GlyphCache.with_drawer(drawer, stride=STRIDE)
    a = cache.render_char("A", 7, 0)
    b = cache.render_char("A", 7, 0)
    assert a == b and len(drawer.calls) == 1, "第二次必须命中，不再调固件"
    st = cache.stats()
    assert (st["hits"], st["misses"], st["draws"]) == (1, 1, 1)


# ---- 9) 颜色名与调色板索引共享同一条目 -------------------------------
def test_named_colours_resolve_to_palette_indices():
    r = FakeRender()
    cache = GlyphCache(render_cb=r, stride=STRIDE, palette=PALETTE_NAMES)
    a = cache.render_char("A", "white", "black")     # -> (7, 0)
    b = cache.render_char("A", 7, 0)                 # 同一个键
    assert a == b
    assert r.calls == [("A", 7, 0)], "名字必须先翻成调色板索引再调渲染"
    assert cache.stats()["hits"] == 1


# ---- 10) 参数校验 -----------------------------------------------------
def test_render_char_rejects_more_than_one_character():
    cache, render = make()
    with pytest.raises(ValueError):
        cache.render_char("AB", 7, 0)
    assert render.calls == [] and cache.stats()["misses"] == 0


def test_blit_requires_writable_buffer():
    cache, _ = make()
    with pytest.raises(TypeError):
        cache.blit(b"\x00" * (STRIDE * CELL_H * BPP), 24, 0, "A", 7, 0)


# ---- 11) crop_cell 自身的边界 ------------------------------------------
def test_crop_cell_window_must_fit_inside_stride():
    buf = b"\x00" * (48 * CELL_H * BPP)
    assert len(crop_cell(buf, 48, x0=24)) == CELL_BYTES, "24+24=48 刚好贴到右边，合法"
    with pytest.raises(ValueError):
        crop_cell(buf, 48, x0=30), "30+24=54 > 48，必须报错"


def test_warm_row_harvests_cells_and_then_hits():
    "整行已经由固件画过时，warm_row 把每个字的格子收进缓存，之后 render_char 命中、不再调固件。"
    STRIDE, CW, CH, BPP = 384, 24, 48, 4
    drawn = []
    cache = GlyphCache(render_cb=lambda ch, fg, bg: (drawn.append(ch), bytes([7]) * (CW * CH * BPP))[1],
                       stride=STRIDE)
    text, fg, bg = "AB", 7, 0
    row = bytearray(STRIDE * CH * BPP)
    for i, ch in enumerate(text):
        x0 = 24 * (i + 1)
        val = ord(ch)
        for y in range(CH):
            lo = (y * STRIDE + x0) * BPP
            row[lo:lo + CW * BPP] = bytes([val]) * (CW * BPP)
    added = cache.warm_row(row, text, fg, bg, stride=STRIDE)
    assert added == 2, "应收割 2 个格子，实际 %r" % (added,)
    assert cache.draws == 0, "收割不应该反过来调固件"
    assert cache.has_row(text, fg, bg) is True
    assert cache.missing_in_row("ABC", fg, bg) == 1
    cell = cache.render_char("A", fg, bg)
    assert cache.draws == 0 and cache.hits == 1
    assert cell[0] == ord("A")

# ---- E51：seed()（跨会话字形图集的官方接口，2026-12-14 新增）----
def test_seed_fills_missing_and_returns_count():
    cache, r = make()
    cell = FakeRender()("A", 0, 0)
    added = cache.seed({("A", 0, 0): cell})
    assert added == 1
    assert cache.render_char("A", 0, 0) == cell
    assert r.calls == [], "seed 进来的格子命中后不该再调固件"


def test_seed_does_not_overwrite_existing_cell():
    cache, _r = make()
    drawn = cache.render_char("A", 0, 0)          # 先让「固件」画一次
    fake = bytes([0x11]) * CELL_BYTES
    added = cache.seed({("A", 0, 0): fake})
    assert added == 0
    assert cache.render_char("A", 0, 0) == drawn, "已画过的格子不许被图集覆盖"


def test_seed_rejects_bad_cell_or_key():
    cache, _r = make()
    with pytest.raises(ValueError):
        cache.seed({("A", 0, 0): b"\x00" * (CELL_BYTES - 1)})
    with pytest.raises(ValueError):
        cache.seed({"A": b"\x00" * CELL_BYTES})
    with pytest.raises(TypeError):
        cache.seed([("A", 0, 0)])


def test_atlas_prime_prefers_glyph_cache_seed():
    "GlyphAtlas.prime 优先走 GlyphCache.seed（官方 API），不再直接碰 _cells。"
    from k3ii.ui.glyph_atlas import GlyphAtlas
    cache, _r = make()
    seen = {}
    real_seed = cache.seed

    def spy(cells):
        seen["n"] = len(cells)
        return real_seed(cells)

    cache.seed = spy
    atlas = GlyphAtlas(cells={("A", 0, 0): bytes([1]) * CELL_BYTES})
    added = atlas.prime(cache)
    assert seen.get("n") == 1 and added == 1
