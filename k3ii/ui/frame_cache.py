# -*- coding: utf-8 -*-
"""页面帧缓存（R06）：只重画**变了的那几行**，其余行直接复用上一帧的像素。

为什么需要它（实测 2026-12-13，_analysis/m23_frame_cost.py）：
  固件 draw_string 每画一行要 ~87,000 条指令 ≈ **210 ms**；一页 6 行 ≈ **1.5 s**。
  而交互（上下键换选中项）其实只改两行（原选中、新选中），
  整页重画等于把 4 行没变的像素又算了一遍。

做法：按行缓存「(文本, 前景色, 背景色)」与那一行的像素字节。
  * 行键变了 → 调 drawer 画这一行（单行缓冲），拷进整页缓冲；
  * 行键没变 → 直接跳过（那一行的像素还在整页缓冲里）；
  * 换页（page_key 变）或行数变少 → 整页重画。
诚实边界：缓存只省"重复计算"，**像素仍然是固件画的**；缓存命中不改变任何标注。

纯逻辑 + 依赖注入（drawer 只需有 .draw(...)），因此可以脱离模拟器单测。
"""

DEFAULT_ROW_H = 48
DEFAULT_BPP = 4


class PageFrameCache:
    """行级帧缓存。可选挂一个字形缓存（k3ii/ui/glyph_cache.py）：

    glyph_cache 不为空时，**需要重画的那一行**改由"逐字贴 24x48 字形"完成，
    而不再调一次整行 draw_string。像素验收：_analysis/m25_glyph_bench.py §1 与
    tests/test_ui_frame_cache.py::test_glyph_cache_row_paint_equals_direct_row_paint。
    """

    def __init__(self, stride, row_h=DEFAULT_ROW_H, bpp=DEFAULT_BPP, palette=None,
                 glyph_cache=None):
        self.stride = int(stride)
        self.row_h = int(row_h)
        self.bpp = int(bpp)
        # 颜色名 -> 固件调色板索引的映射；不给就用 drawer 自己的 PALETTE。
        self.palette = palette
        self.row_bytes = self.stride * self.row_h * self.bpp
        self.buf = b""                 # 整页像素
        self.keys = []                 # 每一行的 (text, fg, bg)
        self.page_key = None
        self.drawn = 0                 # 累计"真的调用固件画了几行"
        self.hits = 0                  # 累计"复用了几行"
        self.glyph_cache = glyph_cache # 可选：逐字贴图代替整行 draw_string
        # 一行里"没缓存的格子数"超过这个值，就整行画一次再收割（比逐字各画一次便宜）
        self.glyph_warm_threshold = 6

    # ---- 内部 ------------------------------------------------------
    def _paint_row(self, drawer, text, fg, bg):
        palette = self.palette
        if palette is None:
            palette = getattr(drawer, "PALETTE", None)
        if palette:
            color, back = palette.get(fg, fg), palette.get(bg, bg)
        else:
            color, back = fg, bg
        plain = lambda: drawer.draw(text, 0, 0, lines=1, color=color, bg=back, clear=True)
        if self.glyph_cache is None:
            return plain()
        # 全命中：只要逐格贴（纯拷贝）
        if self.glyph_cache.has_row(text, color, back):
            buf = bytearray(self.row_bytes)
            self.glyph_cache.blit_text(buf, 0, 0, text, color, back, stride=self.stride)
            return bytes(buf)
        # 冷行且缺口多：整行画一次（固件排版），顺手把这一行的格子收进缓存 —— 比逐字各画一次便宜
        if self.glyph_cache.missing_in_row(text, color, back) > self.glyph_warm_threshold:
            row = plain()
            self.glyph_cache.warm_row(row, text, color, back, stride=self.stride)
            return row
        buf = bytearray(self.row_bytes)
        self.glyph_cache.blit_text(buf, 0, 0, text, color, back, stride=self.stride)
        return bytes(buf)

    # ---- 对外 ------------------------------------------------------
    def render(self, drawer, rows, page_key=None):
        """画一页；返回 (buf, drawn_rows, cached_rows)。

        rows 是 [(文本, 前景色, 背景色, 是否选中)]（与 fwmenu.render_page 一致）。
        """
        rows = list(rows)
        new_page = (page_key != self.page_key) or (len(rows) != len(self.keys))
        if new_page:
            self.page_key = page_key
            self.keys = [None] * len(rows)
            self.buf = b"\x00" * (self.row_bytes * len(rows))
        elif len(self.buf) != self.row_bytes * len(rows):
            self.buf = (self.buf + b"\x00" * (self.row_bytes * len(rows)))[:self.row_bytes * len(rows)]
        drawn = cached = 0
        buf = bytearray(self.buf)
        for i, row in enumerate(rows):
            text, fg, bg = row[0], row[1], row[2]
            key = (text, fg, bg)
            if not new_page and self.keys[i] == key:
                cached += 1
                continue
            one = self._paint_row(drawer, text, fg, bg)
            if len(one) != self.row_bytes:
                raise ValueError("单行像素长度不符：%d != %d" % (len(one), self.row_bytes))
            lo = i * self.row_bytes
            buf[lo:lo + self.row_bytes] = one
            self.keys[i] = key
            drawn += 1
        self.buf = bytes(buf)
        self.drawn += drawn
        self.hits += cached
        return self.buf, drawn, cached

    def stats(self):
        total = self.drawn + self.hits
        return {"drawn": self.drawn, "hits": self.hits,
                "hit_rate": (self.hits / total) if total else 0.0}
