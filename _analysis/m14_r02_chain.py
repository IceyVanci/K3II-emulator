
# -*- coding: utf-8 -*-
"""m14_r02_chain —— R02：固件画字 -> 固件层上传 0x024F4D14 -> DPU 窗口，并逐字核对。"""
import os, struct, sys, zlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE):
    if p not in sys.path: sys.path.insert(0, p)
import profiles
from k3ii.host.display_bringup import DisplayBringup
from k3ii.devices.dpu import find_dpu, window_of

DRAW_STRING = 0x0282AC54
FRAME_FN = 0x024F4D14
BASE = 0x50000000
W, ROWS = 320, 48
STRIDE = W
SIZE = STRIDE * ROWS * 4          # 61,440
N = SIZE // 32                    # 1920：窗口 A 一次正好搬完整个缓冲
M = 2

A = BASE
B = BASE + 0x20000
C = BASE + 0x28000
D = BASE + 0x38000
E = BASE + 0x3C000
X = BASE + 0x4C000
DESC = BASE + 0x50000
STK = BASE + 0x58000
STUB = BASE + 0x5F000

def png(path, w, h, rows_rgb):
    raw = b"".join(b"\x00" + bytes(r) for r in rows_rgb)
    def chunk(t, d):
        c = t + d
        return struct.pack(">I", len(d)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))

cpu, prof = profiles.build("P-resume")
br = DisplayBringup(cpu)
dpu = find_dpu(cpu)
uc = cpu.mu
for off in (0x20000, 0x8000, 0x10000, 0x4000, 0x10000, 0x1000):
    pass
# 清零整片 + 放字符串
for area, ln in ((A, SIZE), (B, 0x8000), (C, 0x10000), (D, 0x4000), (E, 0x10000), (X, 0x1000)):
    uc.mem_write(area, b"\x00" * ln)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
uc.mem_write(br.base + 0x1000, b"PENTAX K-3 II\x00")
uc.mem_write(STK, struct.pack("<5I", A, STRIDE, 0, 7, 0))
ret = br.call(DRAW_STRING, r0=A, r1=br.base + 0x1000, r2=0, r3=0, sp=STK, limit=3_000_000)
text_buf = bytes(uc.mem_read(A, SIZE))
nz = sum(1 for i in range(0, SIZE, 4) if text_buf[i:i+4] != b"\x00\x00\x00\x00")
print("[1] draw_string 返回 %r，非零像素 %d" % (ret, nz))

# 描述块：10 个字 + +0x28
uc.mem_write(DESC, struct.pack("<10I", N, A, B, C, D, E, M, D, E, D))
uc.mem_write(DESC + 0x28, struct.pack("<I", X))
dpu.reset()
ret2 = br.call(FRAME_FN, r0=DESC, limit=6_000_000)
print("[2] layer_upload 返回 %r，commit=0x%08X，frames=%d，hits=%d"
      % (ret2, dpu._u32(dpu.base + 0x1C) if hasattr(dpu, "_u32") else -1, len(dpu.frames), dpu.hits))
dpu.finalize()
print("    窗口写次数：", {("0x%X" % (dpu.base + k)): v for k, v in dpu.window_counts(0).items()})

frame = dpu.frames[0]
winA = [e for e in frame["capture"] if window_of(e[0]) == 0x11000]
print("[3] 窗口 A 捕获 %d 条（期望 %d）" % (len(winA), N * 8))
got = bytearray()
for e in winA:
    got += int(e[1]).to_bytes(4, "little")
same = sum(1 for i in range(0, min(len(got), SIZE), 4) if got[i:i+4] == text_buf[i:i+4])
print("    与固件绘制的缓冲逐字相同：%d / %d 字（%.2f%%）" % (same, SIZE // 4, 100.0 * same / (SIZE // 4)))

img = []
for y in range(ROWS):
    row = bytearray()
    for x in range(W):
        o = (y * W + x) * 4
        v = int.from_bytes(got[o:o+4], "little")
        row += bytes(((v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF))
    img.append(row)
png(os.path.join(HERE, "frame_b2_chain.png"), W, ROWS, img)
print("[4] 已写 _analysis/frame_b2_chain.png（内容来自 DPU 捕获，不是本地缓冲）")
