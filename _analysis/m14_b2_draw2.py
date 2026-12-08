
# -*- coding: utf-8 -*-
"""m14_b2_draw2 —— R01b：把 draw_string 画到一块干净的宿主缓冲，验证像素。"""
import os, struct, sys, zlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE):
    if p not in sys.path: sys.path.insert(0, p)
import profiles
from k3ii.host.display_bringup import DisplayBringup

DRAW_STRING = 0x0282AC54
DEST = 0x50000000          # 干净缓冲（DRAM 惰性映射）
STRIDE = 320               # 像素/行
ROWS = 96

def png(path, W, H, rows_rgb):
    raw = b"".join(b"\x00" + bytes(r) for r in rows_rgb)
    def chunk(t, d):
        c = t + d
        return struct.pack(">I", len(d)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)
    hdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", hdr)
                           + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))

cpu, prof = profiles.build("P-resume")
br = DisplayBringup(cpu)
STR = br.base + 0x1000
STK = br.base + 0x3000
cpu.mu.mem_write(DEST, b"\x00" * (STRIDE * ROWS * 4))
text = b"PENTAX K-3 II\x00"
cpu.mu.mem_write(STR, text)
cpu.mu.mem_write(STK, struct.pack("<5I", DEST, STRIDE, 0, 7, 0))

ret = br.call(DRAW_STRING, r0=DEST, r1=STR, r2=0, r3=0, sp=STK, limit=3_000_000)
print("draw_string 返回 %r，ins=%d" % (ret, cpu.ins))

dump = bytes(cpu.mu.mem_read(DEST, STRIDE * ROWS * 4))
nz = [i for i in range(0, len(dump), 4) if dump[i:i+4] != b"\x00\x00\x00\x00"]
print("非零像素：%d / %d" % (len(nz), STRIDE * ROWS))
if nz:
    cols = [(o // 4) % STRIDE for o in nz]
    rows = [(o // 4) // STRIDE for o in nz]
    print("占用：列 %d..%d，行 %d..%d" % (min(cols), max(cols), min(rows), max(rows)))
    vals = {}
    for o in nz:
        v = int.from_bytes(dump[o:o+4], "little")
        vals[v] = vals.get(v, 0) + 1
    print("像素值分布：", [(hex(k), v) for k, v in sorted(vals.items(), key=lambda kv: -kv[1])[:6]])
img = []
for y in range(ROWS):
    row = bytearray()
    for x in range(STRIDE):
        v = int.from_bytes(dump[(y*STRIDE+x)*4:(y*STRIDE+x)*4+4], "little")
        row += bytes(((v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF))
    img.append(row)
png(os.path.join(HERE, "frame_b2_draw.png"), STRIDE, ROWS, img)
print("已写 _analysis/frame_b2_draw.png")
