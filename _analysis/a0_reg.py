
# -*- coding: utf-8 -*-
"""A-0 测量：固件的「硬件资源」登记表里，资源 id -> 实际读的地址 + 掩码。

【为什么要测这个】
CSwitchService 读按键不是直接读 MMIO，而是经过资源层：
    resobj = 0x02026CB0(registry, id)          ; id 如 0x42
    level  = ([[resobj+0x10]] & [resobj+0x24]) ; 0x0202C88C 就是这么读的
所以要知道「模拟器该在哪个地址造什么电平」，必须先拿到 [resobj+0x10] / [+0x24]。
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import unicorn.arm_const as A
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
from k3ii.host.probe import GuestCall

IMG = os.path.join(here, "p0_image.bin")
CK = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
c, _ = S.restore(open(IMG, "rb").read(), S.read(CK), mode="strict", with_devices=True)
uc = c.mu
gc = GuestCall(c)

def u32(a):
    try:
        return int.from_bytes(bytes(uc.mem_read(a, 4)), "little")
    except Exception:
        return None

def callr(fn, args, limit=200000):
    ok = gc.call(fn, args, limit)
    return uc.reg_read(A.UC_ARM_REG_R0) & 0xFFFFFFFF, ok

print("=== 1. 资源登记表基址 0x02026C00() ===")
reg, ok = callr(0x02026C00, [], 200000)
print("   返回 0x%08X  (调用正常返回: %s)" % (reg, ok))
print("   该地址前 8 字: %s" % " ".join("%08X" % (u32(reg+4*i) or 0) for i in range(8)))
print()

IDS = [0x31, 0x32, 0x33, 0x34, 0x35, 0x42, 0x49, 0x48, 0x4D, 0x8E, 0x8F, 0x90, 0x91, 0xA0, 0xA1, 0xA2, 0x138, 0x13A]
print("=== 2. 逐 id 取 resobj 并解引用 ===")
print("%-6s %-10s %-34s %-10s %-10s %s" % ("id", "resobj", "resobj+0x00..0x2C", "+0x10->addr", "[addr]", "+0x24 mask"))
for i in IDS:
    obj, ok = callr(0x02026CB0, [reg, i], 200000)
    if not obj:
        print("0x%03X  0x%08X  (取不到)" % (i, obj))
        continue
    w = [u32(obj + 4*k) for k in range(12)]
    wstr = " ".join("%08X" % (x if x is not None else 0) for x in w[:8])
    p10 = w[4]
    val = u32(p10) if p10 else None
    mask = w[9]
    print("0x%03X  0x%08X  %-34s 0x%08X %-10s 0x%08X" % (
        i, obj, wstr, p10 or 0,
        ("0x%08X" % val) if val is not None else "--",
        mask if mask is not None else 0))
