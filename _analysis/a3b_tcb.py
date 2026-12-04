
# -*- coding: utf-8 -*-
"""A-3b：TCB 槽 77（等句柄 128）与句柄 117 的消费者到底等的是什么位。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
r8  = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
TCB_TABLE, TCB_STRIDE = 0x409F8008, 0xF0
OBJ_TABLE, OBJ_STRIDE = 0x40A01808, 0x20
h2a = lambda h: OBJ_TABLE + (h-1)*OBJ_STRIDE

print("=== 句柄 117 / 128 对象前 0x20 字节 ===")
for h in (117, 128):
    a = h2a(h)
    print("  句柄%3d @0x%08X: %s" % (h, a, " ".join("%08X" % r32(a+4*k) for k in range(8))))
print()
print("=== 等句柄 117 或 128 的任务 ===")
for s in range(96):
    t = TCB_TABLE + s*TCB_STRIDE
    try: st = r8(t+0x3B); w = r32(t+0x4C)
    except Exception: break
    if w in (h2a(117), h2a(128)):
        print("  槽 %2d 状态=%d 等待句柄 %d" % (s, st, (w-OBJ_TABLE)//OBJ_STRIDE+1))
print()
for slot in (77,):
    t = TCB_TABLE + slot*TCB_STRIDE
    print("=== TCB 槽 %d 全 0xF0 字节（4 字一行）===" % slot)
    for row in range(0, 0xF0, 16):
        print("  +0x%02X: %s" % (row, "  ".join("%08X" % r32(t+row+4*k) for k in range(4))))
    print()
    arg = r32(t+0x0C); vt = r32(arg); main = r32(vt+8) if vt else None
    print("  入口 arg=0x%08X vtable=0x%08X main=0x%08X" % (arg or 0, vt or 0, main or 0))
