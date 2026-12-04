
# -*- coding: utf-8 -*-
"""E-17：那 3 个休眠(状态 8)的任务是谁？UI 呈现泵(槽 66)现在是什么状态？"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
r8  = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
TB, ST = 0x409F8008, 0xF0
ot = 0x40A01808
h2a = lambda h: ot + (h-1)*0x20
def info(s):
    t = TB + s*ST
    st = r8(t+0x3B); w = r32(t+0x4C); arg = r32(t+0x0C)
    main = None
    if arg:
        try:
            vt = r32(arg); main = r32(vt+8) if vt else None
        except Exception: pass
    name = "--"
    if w:
        h = (w - ot)//0x20 + 1
        try: name = "句柄 %d" % h
        except Exception: pass
    return st, w, arg, main, name
print("=== 状态 8（休眠）的任务 ===")
for s in range(96):
    st, w, arg, main, nm = info(s)
    if st == 8:
        print("  槽 %2d 状态=8 等待对象=0x%08X(%s) arg=0x%08X main=%s"
              % (s, w, nm, arg, ("0x%08X" % main) if main else None))
print()
print("=== 状态 0 的任务 ===")
for s in range(96):
    st, w, arg, main, nm = info(s)
    if st == 0:
        print("  槽 %2d 状态=0 等待对象=0x%08X arg=0x%08X main=%s"
              % (s, w, arg, ("0x%08X" % main) if main else None))
print()
print("=== 槽 66 与 77 详情 ===")
for s in (66, 77):
    t = TB + s*ST
    print("  槽 %d: 状态=%d 等待对象=0x%08X arg=0x%08X" % (s, r8(t+0x3B), r32(t+0x4C), r32(t+0x0C)))
    for row in range(0, 0x100, 16):
        print("      +0x%02X: %s" % (row, " ".join("%08X" % r32(t+row+4*k) for k in range(4))))
