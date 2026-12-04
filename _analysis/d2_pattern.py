
# -*- coding: utf-8 -*-
"""D-2：帧缓冲里到底是什么图案？按 16bpp 量化条纹周期。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
FB = 0x20A00000; W, H = 512, 368
raw = bytes(uc.mem_read(FB, W*H*2))
def px(x, y):
    o = (y*W + x)*2
    return raw[o] | (raw[o+1] << 8)
print("=== 第 10 行前 40 个像素（16bpp 原值）===")
print("  " + " ".join("%04X" % px(x, 10) for x in range(0, 40)))
print()
print("=== 第 200 行前 40 个像素 ===")
print("  " + " ".join("%04X" % px(x, 200) for x in range(0, 40)))
print()
print("=== 同一列（x=100）前 24 行 ===")
print("  " + " ".join("%04X" % px(100, y) for y in range(0, 24)))
print()
# 每行非零像素数
row_nz = [sum(1 for x in range(W) if px(x, y)) for y in range(H)]
print("有内容的行区间：", end="")
runs = []
start = None
for y, n in enumerate(row_nz):
    if n and start is None: start = y
    if not n and start is not None:
        runs.append((start, y-1)); start = None
if start is not None: runs.append((start, H-1))
print(" ".join("%d-%d" % r for r in runs))
print()
# 列方向周期
vals10 = [px(x, 10) for x in range(64)]
print("第 10 行前 64 列的去重值: %s" % sorted(set(vals10)))
vals200 = [px(x, 200) for x in range(64)]
print("第 200 行前 64 列的去重值: %s" % sorted(set(vals200)))
def period(seq):
    for p in range(1, 33):
        if all(seq[i] == seq[i-p] for i in range(p, len(seq))):
            return p
    return None
print("第 10 行列方向周期: %s" % period(vals10))
print("第 200 行列方向周期: %s" % period(vals200))
col = [px(100, y) for y in range(0, 200)]
print("x=100 行方向周期: %s  去重值 %s" % (period(col), sorted(set(col))[:6]))
