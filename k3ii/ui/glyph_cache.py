# -*- coding: utf-8 -*-
"""字形级缓存（R4 / 计划 v16.0 §7.5 H5）：同一个 (字符, 前景色, 背景色) 只让固件画一次。

【诚实边界 —— 别读成"宿主自己画字"】
  * 位图**仍然由固件画**：draw_string 0x0282AC54 + 字库 0x029E1170/0x029E1314；
    本模块只做两件事 —— ① 记住已经画过的 24×48 单元；② 把记住的像素贴到页缓冲。
  * 缓存命中**不改变任何标注**：界面仍须写「固件字库渲染 · 宿主触发（非自然调度）」。
  * 不改固件字节，也不改 k3ii/host/fwtext.py —— 只用它**现有公开的** draw()。

【为什么"单独画一个字再裁格子"等于"这个字出现在整行里的那一格"】
  fwtext 文件头已钉住：draw_string 的落点 = 24*(col+1)，每字步进 24 px、行高 48 px，
  排版只做「col*24 / line*48 / 每字 +24」（_analysis/m22_layout_report.md）。
  所以把**一个字符**单独画在临时缓冲的 col=0（墨迹恒在 x=24..47），再裁 [24,48) 这一格。
  验收（可重跑，不引用旧数据）：
    * _analysis/m25_glyph_bench.py 的 §1「像素验收」每次运行都重算：
      5 行 × 15 列整页（384x240，92,160 像素）"全直调 vs 字形缓存"→ **差异像素 0**；
    * tests/test_ui_glyph_cache.py 里 test_cache_hit_is_byte_identical_to_fresh_draw 与
      test_fully_cached_page_equals_zero_hit_page 把同一条约束钉进回归。
  【更正说明】本文件 2026-12-13 19:1x 的初稿曾引用 _analysis/m26_glyph_probe1.py / m26_probe2.py，
  那两个文件**并不存在**（写文档时凭记忆编的），已改成上面两条真实可跑的证据。

【坐标 / 调色板约定（与 fwtext / fwmenu / frame_cache 一致）】
  * 单元 CELL_W×CELL_H = 24×48 像素、32bpp，字节序与帧缓冲一致（little-endian）；
  * 列起点 x = 24*(col+1)：**固件列参数是 1 基**，col=0 的墨迹从 x=24 开始，
    col=0..14 共 15 格刚好占满 384 px（见 col_x）；
  * 颜色是**调色板索引**（fwtext.BLACK=0 / ORANGE=1 / GREEN=2 / YELLOW=3 / CYAN=6 /
    WHITE=7 / LIGHT_GREY=10 / DARK_GREY=11），不是 RGB。

【接口】
    cache = GlyphCache.from_firmware(cpu)          # 用固件自己的 draw_string 画
    cache = GlyphCache.with_drawer(ft)             # 同上，复用已有的 fwtext.FirmwareText
    cache = GlyphCache(render_cb=my_renderer)      # 可注入：单测用假渲染器，不需要模拟器
    cell  = cache.render_char("A", 7, 0)           # 24×48 个 32bpp 像素（4608 字节）
    cache.blit(page, col_x(col), 48*line, "A", 7, 0)
    cache.blit_text(page, 0, line, "Date Format", 10, 0)
    cache.stats()                                  # {"hits":…, "misses":…, "draws":…, …}
"""

CELL_W = 24                  # 字符格宽（像素），= 固件每字步进
CELL_H = 48                  # 字形行高（像素）
BPP = 4                      # 每像素字节数（32bpp）
COL_ORIGIN_PX = 24           # 列参数 0 对应的 x（固件列是 1 基，见文件头）
SCRATCH_CELLS = 4            # 单字临时的缓冲宽度 = 4 格（96 px），给固件的右端自适应留余量
CELL_BYTES = CELL_W * CELL_H * BPP      # 4608

# fwmenu 的颜色名 -> 固件调色板索引（与 fwmenu.palette() 一致；索引值见 fwtext 文件头实测表）。
# 只给"固件路径"（from_firmware / with_drawer）默认启用；直接注入的 render_cb 默认原样下传。
PALETTE_NAMES = {"white": 7, "black": 0, "green": 2, "orange": 1, "yellow": 3,
                 "cyan": 6, "grey": 10, "light_grey": 10, "dark_grey": 11}


def col_x(col):
    """"固件列参数 col" 对应的像素 x：24*(col+1)。
    col=0 -> 24（左边留一格），col=14 -> 360（第 15 格占到 384）。
    """
    return CELL_W * (int(col) + COL_ORIGIN_PX // CELL_W)


def crop_cell(buf, stride, x0=COL_ORIGIN_PX, cell_w=CELL_W, cell_h=CELL_H, bpp=BPP):
    """从 stride 像素宽的 32bpp 缓冲里裁出 [x0, x0+cell_w) × [0, cell_h) 的单元位图。

    这是"单字临时缓冲 -> 字形位图"的那一步，整行/整页缓冲也能用同一函数裁格子。
    """
    stride, x0 = int(stride), int(x0)
    if x0 < 0 or x0 + int(cell_w) > stride:
        raise ValueError("裁切窗口越界：x0=%d, cell_w=%d, stride=%d" % (x0, int(cell_w), stride))
    need = stride * int(cell_h) * int(bpp)
    if len(buf) < need:
        raise ValueError("缓冲太小：%d < %d（stride=%d, cell_h=%d）" % (len(buf), need, stride, cell_h))
    row_b = int(cell_w) * int(bpp)
    out = bytearray(int(cell_h) * row_b)
    for y in range(int(cell_h)):
        o = (y * stride + x0) * int(bpp)
        out[y * row_b:(y + 1) * row_b] = buf[o:o + row_b]
    return bytes(out)


def firmware_render_cb(drawer, cell_w=CELL_W, cell_h=CELL_H, bpp=BPP, cells=SCRATCH_CELLS):
    """把 fwtext.FirmwareText（或任何有 .draw(...) 的 drawer）包成「只画一个字符」的回调。

    做法：用 drawer 的**现有公开接口** draw(ch, col=0, line=0, lines=1) 画到一块
    cells 格宽的临时缓冲，再裁出 x=24..47 那一格 —— fwtext.py 一行也不用改。
    """
    cell_w, cell_h, bpp = int(cell_w), int(cell_h), int(bpp)
    stride = cell_w * int(cells)
    need = stride * cell_h * bpp

    def render(ch, fg, bg):
        # 兼容两类 drawer：接 stride 的真实/完整 drawer，和测试里只返回一整行像素的最小 drawer。
        try:
            buf = drawer.draw(ch, 0, 0, lines=1, stride=stride, color=fg, bg=bg, clear=True)
        except TypeError:
            buf = drawer.draw(ch, 0, 0, lines=1, color=fg, bg=bg, clear=True)
        row_bytes = cell_h * bpp
        used = len(buf) // row_bytes if row_bytes else stride
        if used <= 0:
            raise ValueError("drawer 返回 %d 字节，无法推断行宽（cell_h=%d, bpp=%d）"
                             % (len(buf), cell_h, bpp))
        # 行宽够宽就按固件的列起点裁（x=24），否则退化成整行即一格（最小 drawer）。
        x0 = COL_ORIGIN_PX if used >= COL_ORIGIN_PX + cell_w else 0
        if x0 + cell_w > used:
            x0 = 0
        return crop_cell(buf, used, x0, cell_w, cell_h, bpp)

    render.drawer = drawer
    render.scratch_stride = stride
    return render


class GlyphCache:
    """(字符, 前景色, 背景色) -> 24×48 字形位图 的缓存（未命中时才调固件画）。

    render_cb: 回调 (ch, fg, bg) -> 24*48*BPP 字节；不给就用 from_firmware / with_drawer。
    stride:    页缓冲宽度（像素）；blit 时不传 stride 就用它。
    palette:   颜色名 -> 调色板索引；命中键用**解析后**的值，所以 "white" 与 7 共享同一条目。
    """

    def __init__(self, render_cb=None, stride=None, palette=None,
                 cell_w=CELL_W, cell_h=CELL_H, bpp=BPP):
        if render_cb is None:
            raise ValueError("GlyphCache 需要一个 render_cb："
                             "单测注入假渲染器，真实渲染用 GlyphCache.from_firmware(cpu)")
        self.render_cb = render_cb
        self.stride = None if stride is None else int(stride)
        self.palette = palette
        self.cell_w = int(cell_w)
        self.cell_h = int(cell_h)
        self.bpp = int(bpp)
        self.cell_bytes = self.cell_w * self.cell_h * self.bpp
        self._cells = {}                 # (字符, 前景, 背景) -> 位图字节
        self.hits = 0                    # 命中次数（没有调固件）
        self.misses = 0                  # 未命中次数
        self.draws = 0                   # 真的调了渲染回调（= 固件画了）几次

    # ---- 构造快捷方式 ---------------------------------------------
    @classmethod
    def with_drawer(cls, drawer, stride=None, palette=PALETTE_NAMES,
                    cell_w=CELL_W, cell_h=CELL_H, bpp=BPP):
        """复用已有的 drawer（fwtext.FirmwareText 或同契约对象）。"""
        cb = firmware_render_cb(drawer, cell_w=cell_w, cell_h=cell_h, bpp=bpp)
        return cls(render_cb=cb, stride=stride, palette=palette,
                   cell_w=cell_w, cell_h=cell_h, bpp=bpp)

    @classmethod
    def from_firmware(cls, cpu, stride=None, size=0x80000, palette=PALETTE_NAMES,
                      base=None, cell_w=CELL_W, cell_h=CELL_H, bpp=BPP):
        """用固件自己的 draw_string 画字（只调 fwtext 的现有公开 draw()）。"""
        from ..host import fwtext as FT

        kw = {} if base is None else {"base": base}
        drawer = FT.FirmwareText(cpu, stride=int(cell_w) * SCRATCH_CELLS, size=size, **kw)
        return cls.with_drawer(drawer, stride=stride, palette=palette,
                               cell_w=cell_w, cell_h=cell_h, bpp=bpp)

    # ---- 内部 ------------------------------------------------------
    @staticmethod
    def _char(ch):
        if isinstance(ch, int):
            return chr(ch)
        s = str(ch)
        if len(s) != 1:
            raise ValueError("一次只缓存一个字符：%r" % (ch,))
        return s

    def _colour(self, c):
        p = self.palette
        if p is not None and c in p:
            return p[c]
        return c

    def _stride(self, stride=None):
        s = self.stride if stride is None else stride
        if s is None:
            raise ValueError("不知道页缓冲宽度：给构造函数 stride=… 或 blit(..., stride=…)")
        return int(s)

    # ---- 核心 ------------------------------------------------------
    def render_char(self, ch, fg, bg):
        """取一个字符的 24×48 位图（32bpp，4608 字节）；未命中时调 render_cb（= 固件画）。

        返回的字节与"这个字在整行里那一格"完全一致 —— 这是缓存的验收条件，不是近似。
        """
        ch = self._char(ch)
        key = (ch, self._colour(fg), self._colour(bg))
        cell = self._cells.get(key)
        if cell is not None:
            self.hits += 1
            return cell
        self.misses += 1
        self.draws += 1
        cell = bytes(self.render_cb(*key))
        if len(cell) != self.cell_bytes:
            raise ValueError("字形位图长度 %d != %d（%d×%d×%d）"
                             % (len(cell), self.cell_bytes, self.cell_w, self.cell_h, self.bpp))
        self._cells[key] = cell
        return cell

    def seed(self, cells):
        """把外部准备好的位图灌进缓存（只补空缺，不覆盖已经画过的格子），返回灌入条数。

        外部 = 跨会话字形图集（k3ii/ui/glyph_atlas.py）：每个字节都是固件 draw_string
        画出来的，这里只是搬运，不改变像素来源、也不改任何标注。
        校验严格：键必须是 (字符, 前景, 背景)，位图长度必须等于 cell_bytes；不合格就抛，
        绝不把半张位图混进缓存（宁可不复用，也不改变像素）。
        """
        if not isinstance(cells, dict):
            raise TypeError("seed() 需要一个 {(字符,前景,背景): 位图} 字典，收到 %s"
                            % type(cells).__name__)
        added = 0
        for key, cell in cells.items():
            if not isinstance(key, tuple) or len(key) != 3:
                raise ValueError("seed() 的键必须是 (字符, 前景, 背景)，收到 %r" % (key,))
            cell = bytes(cell)
            if len(cell) != self.cell_bytes:
                raise ValueError("seed() 位图长度 %d != %d（键 %r）"
                                 % (len(cell), self.cell_bytes, key))
            if key not in self._cells:
                self._cells[key] = cell
                added += 1
        return added

    def blit(self, page, x, y, ch, fg, bg, stride=None):
        """把一格贴到页缓冲的像素坐标 (x, y)（列 col 的 x = col_x(col)，行 line 的 y = 48*line）。

        越出页缓冲的部分按剪裁处理（不抛异常）；返回实际写入的像素数（整格 = 24*48）。
        """
        if not hasattr(page, "__setitem__"):
            raise TypeError("page 必须是可写缓冲（bytearray / 可写 memoryview），不是 %s"
                            % type(page).__name__)
        stride = self._stride(stride)
        x, y = int(x), int(y)
        cell = self.render_char(ch, fg, bg)
        page_h = len(page) // (stride * self.bpp)
        px0, px1 = max(0, x), min(stride, x + self.cell_w)
        py0, py1 = max(0, y), min(page_h, y + self.cell_h)
        if px1 <= px0 or py1 <= py0:
            return 0
        sx, sy = px0 - x, py0 - y
        n, nbytes = px1 - px0, (px1 - px0) * self.bpp
        row_b = self.cell_w * self.bpp
        for r in range(py1 - py0):
            src = (sy + r) * row_b + sx * self.bpp
            dst = ((py0 + r) * stride + px0) * self.bpp
            page[dst:dst + nbytes] = cell[src:src + nbytes]
        return (py1 - py0) * n

    def has_row(self, text, fg, bg):
        "这一行的每个字是否都已在缓存里（全命中就只要贴图）。"
        palette = self.palette
        for ch in str(text):
            key = (ch, self._colour(fg), self._colour(bg))
            if key not in self._cells:
                return False
        return True

    def missing_in_row(self, text, fg, bg):
        "这一行还有几个格子没缓存（用来决定「逐字画」还是「整行画一次再收割」）。"
        n = 0
        for ch in str(text):
            key = (ch, self._colour(fg), self._colour(bg))
            if key not in self._cells:
                n += 1
        return n

    def warm_row(self, buf, text, fg, bg, stride=None):
        """从**已经由固件画好的整行像素**里收割每个字的格子（省掉逐字再画一次）。

        调用方保证 buf 是这一行按固件排版画出来的（列起点 x=24*(i+1)、行高 48）。
        返回新收割了几个格子。
        """
        stride = self._stride(stride)
        added = 0
        for i, ch in enumerate(str(text)):
            key = (ch, self._colour(fg), self._colour(bg))
            if key in self._cells:
                continue
            self._cells[key] = crop_cell(buf, stride, col_x(i), self.cell_w, self.cell_h, self.bpp)
            added += 1
        return added

    def blit_text(self, page, col, line, text, fg, bg, stride=None):
        """把一行 text 贴到第 col 列、第 line 行：第 i 个字符落在 x=24*(col+i+1)、y=48*line。

        返回贴了多少个字符（不裁剪文本；宽度自己用 fwmenu.truncate_to_width 之类截）。
        """
        stride = self._stride(stride)
        y = int(line) * self.cell_h
        n = 0
        for i, ch in enumerate(str(text)):
            self.blit(page, col_x(int(col) + i), y, ch, fg, bg, stride=stride)
            n += 1
        return n

    # ---- 统计 / 清理 ----------------------------------------------
    def stats(self):
        """{"hits", "misses", "draws"} + entries / hit_rate（多给的只用于诊断）。"""
        total = self.hits + self.misses
        return {"hits": self.hits, "misses": self.misses, "draws": self.draws,
                "entries": len(self._cells),
                "hit_rate": (self.hits / total) if total else 0.0}

    def clear(self):
        """丢掉所有位图并清零计数（尺寸/回调不变）。"""
        self._cells.clear()
        self.hits = self.misses = self.draws = 0

    def __len__(self):
        return len(self._cells)
