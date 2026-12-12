# -*- coding: utf-8 -*-
"""R02 · 定位 draw_string 的 x 偏置：直接调 glyph_blit(0x0282A940) 与 draw_string 对比落点。"""
import os, sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE):
    if p not in sys.path: sys.path.insert(0, p)
import profiles
from k3ii.host.fwtext import FirmwareText, DRAW_STRING, GLYPH_BLIT, CELL_H

IMG = os.path.join(HERE, "p0_image.bin"); BASE = 0x02000000
STRIDE, LINES = 320, 4
TAB, GDATA = 0x029E1170, 0x029E1314
BG, FG = 0xFE000000, 0xFEFFFFFF

img = open(IMG, "rb").read()
def glyph_ptr(ch):
    off = struct.unpack_from("<I", img, TAB - BASE + (ch - 0x20) * 4)[0]
    return GDATA + off

cpu, _ = profiles.build("P-resume")
ft = FirmwareText(cpu, stride=STRIDE, size=0x40000)
uc = ft.uc
dest = ft.base + ft.buf_off
sp = ft.base + ft.stk_off
nbytes = STRIDE * CELL_H * LINES * 4

def ink(buf):
    ws = [int.from_bytes(buf[i:i+4], "little") for i in range(0, len(buf) - 3, 4)]
    idx = [i for i, v in enumerate(ws) if v == FG]
    if not idx: return None
    cs = [i % STRIDE for i in idx]; rs = [i // STRIDE for i in idx]
    return (min(rs), max(rs), min(cs), max(cs), len(idx))

def call(fn, r0, r1, r2, r3, words):
    uc.mem_write(dest, b"\x00" * nbytes)
    uc.mem_write(sp, struct.pack("<5I", *words))
    ft._call(fn, r0=r0, r1=r1, r2=r2, r3=r3, sp=sp)
    return ink(bytes(uc.mem_read(dest, nbytes)))

print("glyph_ptr('A') = 0x%08X" % glyph_ptr(0x41))
print("\n--- draw_string('A', col=0, line=0) ---")
txt = ft.base + ft.text_off
uc.mem_write(txt, b"A\x00")
print("  墨迹:", call(DRAW_STRING, dest, txt, 0, 0, (dest, STRIDE, 0, 7, 0)))

print("\n--- draw_string('A', col=1, line=0) ---")
print("  墨迹:", call(DRAW_STRING, dest, txt, 1, 0, (dest, STRIDE, 0, 7, 0)))

print("\n--- glyph_blit(fb, glyph_A, x=0, y=0, fb, stride, 0, fg, bg) 直接调 ---")
gp = glyph_ptr(0x41)
print("  墨迹:", call(GLYPH_BLIT, dest, gp, 0, 0, (dest, STRIDE, 0, 7, 0)))

print("\n--- glyph_blit(x=24, y=0) ---")
print("  墨迹:", call(GLYPH_BLIT, dest, gp, 24, 0, (dest, STRIDE, 0, 7, 0)))

print("\n--- glyph_blit(x=0, y=48) ---")
print("  墨迹:", call(GLYPH_BLIT, dest, gp, 0, 48, (dest, STRIDE, 0, 7, 0)))
