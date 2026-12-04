# -*- coding: utf-8 -*-
"""A-1a 第 6 步：完整向量分派表 + 记录表关键项 + 存根目标反汇编。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import struct
import a1a_lib as L
from k3ii.engine import snapshot as S

IMG = open("_analysis/p0_image.bin", "rb").read()
c, _ = S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc = c.mu


def r32(a):
    try:
        return struct.unpack("<I", bytes(uc.mem_read(a, 4)))[0]
    except Exception:
        return None


vec = r32(0x404A7A8C)
tb = r32(0x40308118)
print("向量分派表 = 0x%08X   记录表基址 = 0x%08X" % (vec, tb))

print()
print("=== A. 向量分派表（vec + I*4），只列非零；共探到 0x400 ===")
for I in range(0, 0x400):
    v = r32(vec + I * 4)
    if v:
        print("  [%03X] irq=%4d  0x%08X" % (I, I - 0x20, v))

print()
print("=== B. 记录表 base+(I)*0x40 的完整 0x40 字节（关键 I） ===")
for I in (0x00, 0x04, 0x2F, 0x3D, 0x50, 0xB0, 0xD0, 0xE0):
    a = tb + I * 0x40
    print("  I=0x%02X (irq=%d) @0x%08X" % (I, I - 0x20, a))
    for k in range(0, 0x40, 4):
        print("      +0x%02X = 0x%08X" % (k, r32(a + k)))
    print()

print("=== C. 存根目标是不是函数开头？ ===")
for t in (0x022F3524, 0x022F3528, 0x022F413C, 0x022F453C, 0x025CD6DC,
          0x02152444, 0x022F753C, 0x02151BAC):
    ok, prev = L.is_func_start(t)
    print("  0x%08X  func_start=%s  前一条=%s" % (t, ok, prev))
    L.show(t, 4)
    print()
