
# -*- coding: utf-8 -*-
"""E-11：0x40308E1C 这个结构体长什么样（它就是被 0x0213CEAC 查询的那个集合）。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
for base in (0x40308E1C, 0x40308E1C-0x10):
    print("=== 0x%08X 起 16 字 ===" % base)
    for k in range(16):
        print("  +0x%02X = 0x%08X" % (k*4, r32(base+4*k)))
    print()
print("=== 位图假设检验：如果 0x40308E1C+0x10 起是位图，前 4 字的位 ===")
for off in (0x00, 0x04, 0x08, 0x0C, 0x10, 0x14):
    w = r32(0x40308E1C+off)
    print("  +0x%02X = %08X -> 置位 bit %s" % (off, w, [b for b in range(32) if (w>>b)&1][:12]))
