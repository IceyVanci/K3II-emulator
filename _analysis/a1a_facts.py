# -*- coding: utf-8 -*-
"""A-1a 补测：GIC 地址、驱动对象表、表边界。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import struct
from k3ii.engine import snapshot as S

IMG = open("_analysis/p0_image.bin", "rb").read()
c, _ = S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc = c.mu


def rd(a, n=4):
    try:
        return bytes(uc.mem_read(a, n))
    except Exception as e:
        return None


def r32(a):
    b = rd(a)
    return struct.unpack("<I", b)[0] if b else None


def rw(a):
    b = rd(a, 4)
    return rw2(b) if b else None


def rw2(b):
    import struct as s2
    return s2.unpack("<I", b)[0]


print("=== A. 0xFFF80000 这块到底有没有映射 ===")
for a in (0xFFF80000, 0xFFF80000 + 0x10C, 0xF8100000, 0xF810010C, 0xFFF60000):
    v = r32(a)
    print("  [0x%08X] = %s" % (a, ("0x%08X" % v) if v is not None else "**未映射/不可读**"))

print()
print("=== B. 板级映射里 0xF8100000 是哪个设备 ===")
for d in c.router.devices:
    if d.base <= 0xF810010C < d.base + d.size:
        print("  0xF810010C 落在 %s (%s) base=0x%08X size=0x%X"
              % (d.name, type(d).__name__, d.base, d.size))
    if d.base <= 0xFFF80000 < d.base + d.size:
        print("  0xFFF80000 落在 %s" % d.name)

print()
print("=== C. GIC（PL390）CPU 接口寄存器实测值 ===")
for off, name in [(0x100, "ICCICR 使能"), (0x104, "ICCPMR 优先级掩码"),
                  (0x108, "ICCBPR 二进制点"), (0x10C, "ICCIAR 取中断"),
                  (0x110, "ICCEOIR 应答"), (0x114, "ICCRPR 运行优先级")]:
    print("  [0x%08X] %-20s = 0x%08X" % (0xF8100000 + off, name, r32(0xF8100000 + off)))

print()
print("=== D. 驱动对象表（0xB0 的二层目标） ===")
drv_base = r32(0x026EC548)
print("  字面量 0x026EC548 = 0x%08X" % drv_base)
for irq in (0, 0x1D, 0x50, 0x90, 0xB0, 0xB1):
    obj = r32(drv_base + irq * 4)
    vt = r32(obj) if obj else None
    fn = r32(vt + 8) if vt else None
    print("  表[0x%02X] = 0x%08X  obj->vtable = 0x%08X  vtable[+8] = 0x%08X"
          % (irq, obj or 0, vt or 0, fn or 0))
print()
print("  对象 0x40B21FA0 的头 0x20 字节：")
obj = r32(drv_base + 0xB0 * 4)
if obj:
    for k in range(0, 0x20, 4):
        print("     +0x%02X = 0x%08X" % (k, r32(obj + k)))
print()
print("=== E. 记录表边界 ===")
n = r32(0x40308114)
tb = r32(0x40308118)
print("  条数=0x%X 基址=0x%08X 范围=0x%08X..0x%08X" % (n, tb, tb, tb + n * 0x40 - 1))
print("  表尾之后（不在分配块内）逐字：")
for k in range(0, 8):
    print("     0x%08X = 0x%08X" % (tb + n * 0x40 + 4 * k, r32(tb + n * 0x40 + 4 * k)))
print("  索引 0x20 与 0xFF 的 +0x04（最两端的 IRQ 记录）：")
for I in (0x20, 0xFF):
    print("     I=0x%02X irq=0x%02X @0x%08X +4=0x%08X"
          % (I, I - 0x20, tb + I * 0x40, r32(tb + I * 0x40 + 4)))
