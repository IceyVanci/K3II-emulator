
# -*- coding: utf-8 -*-
"""m14_b2_draw —— R01：直调固件自己的 draw_string 0x0282AC54，把文字画进固件帧缓冲 0x4040A8C4。"""
import os, struct, sys, zlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE):
    if p not in sys.path: sys.path.insert(0, p)

import profiles
from k3ii.host.display_bringup import DisplayBringup

FB = 0x4040A8C4
DRAW_STRING = 0x0282AC54
PAL_WHITE, PAL_BLACK = 7, 0

def png(path, W, H, rows_rgb):
    raw = b"".join(b"\x00" + bytes(r) for r in rows_rgb)
    def chunk(t, d):
        c = t + d
        return struct.pack(">I", len(d)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)
    hdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", hdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    open(path, "wb").write(data)

cpu, prof = profiles.build("P-resume")
br = DisplayBringup(cpu)
STR = br.base + 0x1000
STK = br.base + 0x3000
text = b"PENTAX K-3 II\x00"
cpu.mu.mem_write(STR, text)
# [sp]=fb, [sp+4]=stride_px, [sp+8]=-, [sp+0xc]=前景色索引, [sp+0x10]=背景色索引
cpu.mu.mem_write(STK, struct.pack("<5I", FB, 320, 0, PAL_WHITE, PAL_BLACK))

ret = br.call(DRAW_STRING, r0=FB, r1=STR, r2=0, r3=0, sp=STK, limit=3_000_000)
print("draw_string 返回：%r（None=没回到桩）" % (ret,))
print("调用后 ins=%d" % cpu.ins)

dump = bytes(cpu.mu.mem_read(FB, 0x18000))
nz = [i for i in range(0, len(dump), 4) if dump[i:i+4] not in (b"\x00\x00\x00\x00", b"\xfe\x00\x00\x00")]
print("帧缓冲非空字数：%d / %d" % (len(nz), len(dump)//4))
if nz:
    print("首个非空字节偏移：0x%X，最后：0x%X" % (nz[0], nz[-1]))
    # 反推 stride：找两行之间有内容的间距
    vals = {}
    for off in nz:
        v = int.from_bytes(dump[off:off+4], "little")
        vals[v] = vals.get(v, 0) + 1
    print("像素值分布（前 6）：", sorted(vals.items(), key=lambda kv: -kv[1])[:6])
    rows = [off // 1280 for off in nz]     # 假定 stride=320px
    print("若 stride=320：行号范围 %d..%d，共 %d 行" % (min(rows), max(rows), len(set(rows))))
    # 出图（stride=320, 高 96 行）
    W, H, STRIPE = 320, 96, 320
    img = []
    for y in range(H):
        row = bytearray()
        for x in range(W):
            o = (y*STRIPE + x)*4
            v = int.from_bytes(dump[o:o+4], "little")
            row += bytes(((v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF))
        img.append(row)
    png(os.path.join(HERE, "frame_b2_draw.png"), W, H, img)
    print("已写 _analysis/frame_b2_draw.png (%dx%d)" % (W, H))
