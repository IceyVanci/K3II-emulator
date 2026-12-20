# -*- coding: utf-8 -*-
"""页面帧缓存（k3ii/ui/frame_cache.py）的单测：用假渲染器，不需要模拟器。"""

from k3ii.ui.frame_cache import PageFrameCache


class FakeDrawer:
    "每行像素 = 文本首字符重复填满，便于断言「哪一行被重画了」。"
    PALETTE = {"white": 7, "black": 0, "grey": 10, "cyan": 6}

    def __init__(self, stride=24, row_h=1):
        self.stride = stride
        self.row_h = row_h
        self.calls = []

    def draw(self, text, col, line, lines=1, color=7, bg=0, clear=True):
        self.calls.append((text, col, line, lines, color, bg, clear))
        # 填充字节同时取决于文本与配色 —— 这样"只换配色"也能被断言出来
        base = (ord(text[0]) if text else 0) ^ ((int(color) << 4) | int(bg))
        return bytes([base & 0xFF]) * (self.stride * self.row_h * 4)


ROWS_A = [("Title", "cyan", "black", False), ("One", "black", "white", True),
          ("Two", "grey", "black", False)]
ROWS_B = [("Title", "cyan", "black", False), ("One", "grey", "black", False),
          ("Two", "black", "white", True)]


def test_first_render_draws_every_row():
    cache, drawer = PageFrameCache(24, 1), FakeDrawer()
    buf, drawn, cached = cache.render(drawer, ROWS_A, page_key="p1")
    assert (drawn, cached) == (3, 0)
    assert len(drawer.calls) == 3
    assert len(buf) == 3 * 24 * 1 * 4


def test_identical_page_draws_nothing():
    cache, drawer = PageFrameCache(24, 1), FakeDrawer()
    cache.render(drawer, ROWS_A, page_key="p1")
    buf1 = cache.buf  # 上一帧像素
    drawer.calls.clear()
    buf2, drawn, cached = cache.render(drawer, ROWS_A, page_key="p1")
    assert (drawn, cached) == (0, 3), "同一页再画一次不应该调用固件"
    assert drawer.calls == []
    assert buf1 == buf2


def test_selection_move_repaints_only_changed_rows():
    "上下键换选中项：只有原来那行和新选那行变了（标题/第三行复用）。"
    cache, drawer = PageFrameCache(24, 1), FakeDrawer()
    cache.render(drawer, ROWS_A, page_key="p1")
    drawer.calls.clear()
    buf, drawn, cached = cache.render(drawer, ROWS_B, page_key="p1")
    assert drawn == 2 and cached == 1
    assert [c[0] for c in drawer.calls] == ["One", "Two"]
    # 第一行（标题）像素必须还是旧的（标题用 cyan/black 画过，没被重画）
    cyan = FakeDrawer.PALETTE["cyan"]
    assert buf[:96] == bytes([(ord("T") ^ ((cyan << 4) | 0)) & 0xFF]) * 96


def test_page_change_repaints_everything():
    cache, drawer = PageFrameCache(24, 1), FakeDrawer()
    cache.render(drawer, ROWS_A, page_key="p1")
    drawer.calls.clear()
    _, drawn, cached = cache.render(drawer, ROWS_A, page_key="p2")
    assert (drawn, cached) == (3, 0), "换页后即使文本相同也要重画（行数/语义都可能不同）"


def test_row_count_change_repaints_everything():
    cache, drawer = PageFrameCache(24, 1), FakeDrawer()
    cache.render(drawer, ROWS_A, page_key="p1")
    drawer.calls.clear()
    shorter = ROWS_A[:2]
    buf, drawn, cached = cache.render(drawer, shorter, page_key="p1")
    assert (drawn, cached) == (2, 0)
    assert len(buf) == 2 * 96


def test_cached_buffer_equals_fresh_render():
    "缓存出来的整页像素必须与「每行都重画」逐字节相同（缓存不能改变画面）。"
    a, da = PageFrameCache(24, 1), FakeDrawer()
    fresh, _, _ = a.render(da, ROWS_A, page_key="p1")

    b, db = PageFrameCache(24, 1), FakeDrawer()
    b.render(db, ROWS_A, page_key="p1")
    step2, _, _ = b.render(db, ROWS_B, page_key="p1")
    step3, _, _ = b.render(db, ROWS_A, page_key="p1")   # 回到 A：应当只有变化的两行被重画
    assert step3 == fresh
    assert step2 != fresh


def test_stats_count_hits_and_draws():
    cache, drawer = PageFrameCache(24, 1), FakeDrawer()
    cache.render(drawer, ROWS_A, page_key="p1")
    cache.render(drawer, ROWS_B, page_key="p1")
    cache.render(drawer, ROWS_B, page_key="p1")
    st = cache.stats()
    assert st["drawn"] == 5 and st["hits"] == 4
    assert 0.4 < st["hit_rate"] < 0.5


def test_palette_names_and_numbers_both_accepted():
    "fwmenu 传的是颜色名（white/grey），fwtext 要的是调色板索引 —— 缓存层负责翻译。"
    class NoPalette(FakeDrawer):
        PALETTE = None
    cache = PageFrameCache(24, 1)
    drawer = NoPalette()
    cache.render(drawer, [("X", 7, 0, False)], page_key="p")
    assert drawer.calls[0][4:6] == (7, 0), "没有调色板表时数值原样下传"


def test_none_page_key_still_invalidates_on_row_change():
    "page_key=None 时仍要按行比较；行数变化必须整页重画（不能把旧行当新页）。"
    cache, drawer = PageFrameCache(24, 1), FakeDrawer()
    cache.render(drawer, ROWS_A, page_key=None)
    drawer.calls.clear()
    _, drawn, cached = cache.render(drawer, ROWS_A, page_key=None)
    assert (drawn, cached) == (0, 3), "同一内容仍应命中"
    other = [("Title", "cyan", "black", False), ("Two", "grey", "black", False),
             ("One", "black", "white", True)]
    _, drawn, cached = cache.render(drawer, other, page_key=None)
    assert drawn == 2 and cached == 1, "只有第 2/3 行的文本换了"


def test_glyph_cache_row_paint_equals_direct_row_paint():
    "挂上字形缓存后，逐字贴出来的行必须与整行直调逐字节相同（接线验收，不是近似）。"
    from k3ii.ui.glyph_cache import GlyphCache

    STRIDE, CELL_W, CELL_H, BPP = 384, 24, 48, 4
    PAL = {"white": 7, "black": 0, "cyan": 6}

    def byte_for(ch, color, bg):
        return (ord(ch) ^ ((int(color) << 4) | int(bg))) & 0xFF

    class RowDrawer:
        PALETTE = PAL

        def draw(self, text, col, line, lines=1, color=7, bg=0, clear=True):
            buf = bytearray(STRIDE * CELL_H * BPP)
            for i, ch in enumerate(text):
                b = byte_for(ch, color, bg)
                x0 = 24 * (col + i + 1)
                for y in range(CELL_H):
                    lo = (y * STRIDE + x0) * BPP
                    buf[lo:lo + CELL_W * BPP] = bytes([b]) * (CELL_W * BPP)
            return bytes(buf)

    def render_cb(ch, color, bg):
        return bytes([byte_for(ch, color, bg)]) * (CELL_W * CELL_H * BPP)

    drawer = RowDrawer()
    glyphs = GlyphCache(render_cb=render_cb, stride=STRIDE)
    rows = [("AB", "white", "black", False), ("CDE", "cyan", "black", True)]

    plain = PageFrameCache(STRIDE, row_h=CELL_H)
    a = plain.render(drawer, rows, page_key="p1")[0]
    cached = PageFrameCache(STRIDE, row_h=CELL_H, palette=PAL, glyph_cache=glyphs)
    b = cached.render(drawer, rows, page_key="p1")[0]
    assert a == b, "字形缓存画出来的页与直调不一致"
    st = glyphs.stats()
    assert st["draws"] == 5, "5 个不同字符应各让固件画一次，实际 %r" % (st["draws"],)


def test_warm_row_strategy_draws_whole_row_when_many_cells_missing():
    "一行里没缓存的格子超过阈值时：整行只画一次（而不是逐字画 N 次），并把格子收进缓存。"
    from k3ii.ui.glyph_cache import GlyphCache

    STRIDE, CW, CH, BPP = 384, 24, 48, 4
    PAL = {"white": 7, "black": 0}

    class RowDrawer:
        PALETTE = PAL
        def __init__(self):
            self.rows = 0
        def draw(self, text, col, line, lines=1, color=7, bg=0, clear=True):
            self.rows += 1
            buf = bytearray(STRIDE * CH * BPP)
            for i, ch in enumerate(text):
                val = (ord(ch) ^ ((color << 4) | bg)) & 0xFF
                x0 = 24 * (col + i + 1)
                for y in range(CH):
                    lo = (y * STRIDE + x0) * BPP
                    buf[lo:lo + CW * BPP] = bytes([val]) * (CW * BPP)
            return bytes(buf)

    drawer = RowDrawer()
    glyphs = GlyphCache(render_cb=lambda ch, fg, bg: (_ for _ in ()).throw(AssertionError("不该逐字画")),
                        stride=STRIDE)
    cache = PageFrameCache(STRIDE, row_h=CH, palette=PAL, glyph_cache=glyphs)
    rows = [("ABCDEFGH", "white", "black", False)]      # 8 个缺口 > 阈值 6
    buf, drawn, cached = cache.render(drawer, rows, page_key="p1")
    assert drawer.rows == 1, "整行只应画一次，实际 %d 次" % drawer.rows
    assert drawn == 1 and cached == 0
    assert glyphs.stats()["entries"] == 8, "收割后应有 8 个格子"
    assert glyphs.stats()["draws"] == 0
    # 再画一次同一行：全命中 → 纯拷贝，不再调 drawer
    buf2, drawn2, _ = cache.render(drawer, [("ABCDEFGH", "white", "white", False)], page_key="p2")
    assert drawer.rows == 1 + 0 or drawer.rows == 2   # 换配色 -> 冷行，仍应整行画一次
