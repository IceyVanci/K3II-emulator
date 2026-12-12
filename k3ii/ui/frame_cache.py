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
    def __init__(self, stride, row_h=DEFAULT_ROW_H, bpp=DEFAULT_BPP, palette=None):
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

    # ---- 内部 ------------------------------------------------------
    def _paint_row(self, drawer, text, fg, bg):
        palette = self.palette
        if palette is None:
            palette = getattr(drawer, "PALETTE", None)
        if palette:
            color, back = palette.get(fg, fg), palette.get(bg, bg)
        else:
            color, back = fg, bg
        return drawer.draw(text, 0, 0, lines=1, color=color, bg=back, clear=True)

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
