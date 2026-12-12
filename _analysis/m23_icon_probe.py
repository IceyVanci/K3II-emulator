# -*- coding: utf-8 -*-
"""R04 动态探针（B2 档：直调固件自己的 glyph_blit 0x0282A940，固件字节零改动）。

目的：
  1) 用**固件自己的渲染器**把「美术资源区」的字形表画出来，肉眼确认这片资源是
     字符字形，而不是图标位图；
  2) 实测 glyph_blit 的几何：是不是写死 24 宽 x 48 高、且内部固定 +24 px 横向偏移
     （若写死，它就不可能被复用来画任意尺寸的图标）。

修正（第一版两个错）：缓冲只有 1 行 48 px，而 y=48 的绘制落在缓冲外 → 读不到墨迹；
墨迹在 x+24 处，第一版只扫了 x..x+23。
现在：缓冲 4 行（就像 m22_layout_glyph.py），墨迹扫描覆盖整幅 stride。

输出：_analysis/m23_icon_glyphs.png（103 个字形的网格图）
"""
import os, sys, struct

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import profiles
from k3ii.host import fwtext as FT
from k3ii.host.fwtext import FirmwareText, GLYPH_BLIT, CELL_W, CELL_H

IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
TAB, GDATA = 0x029E1170, 0x029E1314
STRIDE = 320
LINES = 4
BG, FG = 0, 7

img = open(IMG, "rb").read()


def glyph_ptr(ch):
    return GDATA + struct.unpack_from("<I", img, TAB - BASE + (ch - 0x20) * 4)[0]


def main():
    cpu, _ = profiles.build("P-resume")
    ft = FirmwareText(cpu, stride=STRIDE, size=0x40000)
    uc = ft.uc
    dest = ft.base + ft.buf_off
    sp = ft.base + ft.stk_off
    nbytes = STRIDE * CELL_H * LINES * 4

    def render(gptr, x, y):
        uc.mem_write(dest, b"\x00" * nbytes)
        uc.mem_write(sp, struct.pack("<5I", dest, STRIDE, 0, FG, BG))
        ft._call(GLYPH_BLIT, r0=dest, r1=gptr, r2=x, r3=y, sp=sp)
        return bytes(uc.mem_read(dest, nbytes))

    def bbox(buf):
        px = [int.from_bytes(buf[i:i + 4], "little") for i in range(0, len(buf), 4)]
        idx = [i for i, v in enumerate(px) if v != 0]
        if not idx:
            return None
        r = [i // STRIDE for i in idx]
        c = [i % STRIDE for i in idx]
        return (min(r), max(r), min(c), max(c), len(idx))

    print("=== 实测 1：glyph_blit(x=100, y=48, 字形 'A') 的墨迹范围 ===")
    b = bbox(render(glyph_ptr(0x41), 100, 48))
    print("  bbox (r0,r1,c0,c1,px) =", b)
    if b:
        print("  行 %d..%d（高 %d）、列 %d..%d（宽 %d）"
              % (b[0], b[1], b[1] - b[0] + 1, b[2], b[3], b[3] - b[2] + 1))
        print("  期望：行 <= 95（y+48），列 <= 147（x+24+24-1）")
        print("  => 字形格 %dx%d 写死；横向另有 +24 px 固定偏移" % (CELL_W, CELL_H))

    print("")
    print("=== 实测 2：同一字形换 y 只改变行偏移，形状不变（y=0 vs y=48）===")
    b0 = bbox(render(glyph_ptr(0x41), 0, 0))
    b1 = bbox(render(glyph_ptr(0x41), 0, 48))
    print("  y=0  : bbox =", b0)
    print("  y=48 : bbox =", b1)
    if b0 and b1:
        print("  Δ行 = %d , Δ列 = %d , Δ像素 = %d"
              % (b1[0] - b0[0], b1[2] - b0[2], b1[4] - b0[4]))

    print("")
    print("=== 实测 3：字形指针表条目抽查（值 = 相对 0x%08X 的字节偏移）===" % GDATA)
    for ch in (0x20, 0x21, 0x41, 0x5A, 0x7E, 0x86):
        off = struct.unpack_from("<I", img, TAB - BASE + (ch - 0x20) * 4)[0]
        print("   '%c' (0x%02X): off=0x%05X -> 0x%08X" % (chr(ch), ch, off, GDATA + off))

    # ---- 网格 PNG ----
    chars = list(range(0x20, 0x87))
    per_row = 26
    rows = (len(chars) + per_row - 1) // per_row
    gap = 1
    W = per_row * (CELL_W + gap)
    H = rows * (CELL_H + gap)
    canvas = [[(18, 18, 18)] * W for _ in range(H)]
    drawn = 0
    inks = []
    for k, ch in enumerate(chars):
        buf = render(glyph_ptr(ch), 0, 0)
        ry = (k // per_row) * (CELL_H + gap)
        rx = (k % per_row) * (CELL_W + gap)
        n_ink = 0
        for y in range(CELL_H):
            for x in range(CELL_W):
                o = (y * STRIDE + 24 + x) * 4      # ★ 墨迹在 +24 px 处
                v = int.from_bytes(buf[o:o + 4], "little")
                if v:
                    canvas[ry + y][rx + x] = ((v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF)
                    n_ink += 1
        inks.append((ch, n_ink))
        if n_ink:
            drawn += 1
    out = os.path.join(HERE, "m23_icon_glyphs.png")
    FT._png(out, W, H, [bytes(c for px in row for c in px) for row in canvas])
    print("")
    print("=== 网格 PNG ===")
    print("  0x20..0x86 共 %d 格；有墨迹 %d 格；空白格: %s"
          % (len(chars), drawn,
             ", ".join("0x%02X" % c for c, n in inks if n == 0)))
    print("  像素数区间: min=%d max=%d" % (min(n for _, n in inks), max(n for _, n in inks)))
    print("  文件: %s  (%dx%d, %d 列 x %d 行, 每格 %dx%d+1px)" % (out, W, H, per_row, rows, CELL_W, CELL_H))


if __name__ == "__main__":
    main()
