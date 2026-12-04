
# -*- coding: utf-8 -*-
"""D-1：帧缓冲到底怎么解？16bpp(RGB565) 与 32bpp 各出一张图对比。"""
import sys, os, zlib, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu

def png(path, w, h, rows):
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    def chunk(t, d):
        c = t + d
        return struct.pack(">I", len(d)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)
    hdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", hdr)
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))

FB = 0x20A00000
W, H = 512, 368
# 16bpp RGB565
raw16 = bytes(uc.mem_read(FB, W*H*2))
rows = []
for y in range(H):
    line = bytearray()
    base = y*W*2
    for x in range(W):
        v = raw16[base+x*2] | (raw16[base+x*2+1] << 8)
        r = ((v >> 11) & 0x1F) * 255 // 31
        g = ((v >> 5) & 0x3F) * 255 // 63
        b = (v & 0x1F) * 255 // 31
        line += bytes((r, g, b))
    rows.append(bytes(line))
png(os.path.join(here, "frame_565.png"), W, H, rows)
print("已写 frame_565.png")

# 32bpp：把 4 字节里低 16 位当 565（很多平台就是 565 存在 32 位槽里）
raw32 = bytes(uc.mem_read(FB, W*H*4))
rows = []
for y in range(H):
    line = bytearray()
    base = y*W*4
    for x in range(W):
        v = raw32[base+x*4] | (raw32[base+x*4+1] << 8)
        r = ((v >> 11) & 0x1F) * 255 // 31
        g = ((v >> 5) & 0x3F) * 255 // 63
        b = (v & 0x1F) * 255 // 31
        line += bytes((r, g, b))
    rows.append(bytes(line))
png(os.path.join(here, "frame_32low565.png"), W, H, rows)
print("已写 frame_32low565.png")

# 统计：非零占比
nz16 = sum(1 for i in range(0, W*H*2, 2) if raw16[i] or raw16[i+1])
nz32 = sum(1 for i in range(0, W*H*4, 4) if raw32[i] or raw32[i+1] or raw32[i+2] or raw32[i+3])
print("16bpp 非零像素 %d / %d ; 32bpp 非零像素 %d / %d" % (nz16, W*H, nz32, W*H))
from collections import Counter
c16 = Counter()
for i in range(0, W*H*2, 2):
    c16[raw16[i] | (raw16[i+1] << 8)] += 1
print("16bpp 出现最多的 8 个值: %s" % [(hex(k), v) for k, v in c16.most_common(8)])
