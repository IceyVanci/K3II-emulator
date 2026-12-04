# -*- coding: utf-8 -*-
"""A-1a 第 5 步：从 boot.k3s 恢复，读中断分派相关的全部运行时全局。

复现：
  $PY -u _analysis/a1a_state.py > _analysis/a1a_state.txt 2>&1
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import struct

from k3ii.engine import snapshot as S

IMG = open("_analysis/p0_image.bin", "rb").read()
c, dt = S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc = c.mu
print("restore: %.2fs  ins=%d  pc=0x%08X  cpsr=0x%08X" % (dt, c.ins, uc.reg_read(15), uc.reg_read(25)))


def r32(a):
    try:
        return struct.unpack("<I", bytes(uc.mem_read(a, 4)))[0]
    except Exception as exc:
        return None


def r16(a):
    try:
        return struct.unpack("<H", bytes(uc.mem_read(a, 2)))[0]
    except Exception:
        return None


print()
print("=== 1. 静态字面量（都在镜像里，运行时不变） ===")
for a, what in [(0x02152228, "表基址字面量"),
                (0x02152214, "hook 指针槽"),
                (0x0215222C, "C 分派器字面量"),
                (0x0215221C, "EOI hook 字面量"),
                (0x022EC314, "异常二级表字面量")]:
    print("  [0x%08X] = 0x%08X   (%s)" % (a, r32(a), what))

print()
print("=== 2. 运行时全局 ===")
for a, what in [(0x40308118, "IRQ 记录表基址指针 [0x40308118]"),
                (0x4030832C, "_handoff 曾报告的表"),
                (0x404A7A8C, "异常二级表指针 [0x404A7A8C]")]:
    v = r32(a)
    print("  [0x%08X] = 0x%08X   (%s)" % (a, v if v is not None else 0xDEAD, what))

print()
print("=== 3. 0x404A7A8C 指向的异常/IRQ 二级表（前 0x60 项） ===")
base2 = r32(0x404A7A8C)
if base2:
    print("  表基址 = 0x%08X" % base2)
    for i in range(0x60):
        v = r32(base2 + i * 4)
        if v is None:
            print("   [%02X] 读失败" % i); break
        if v or i < 8:
            print("   [%02X] (irq=%d) = 0x%08X" % (i, i - 0x20, v))

print()
print("=== 4. IRQ 记录表（base = [0x40308118]，项宽 0x40） ===")
tb = r32(0x40308118)
print("  base = 0x%08X" % (tb if tb else 0))
if tb:
    print("  I    addr        +00       +04       +08       +0C       +1C(u16)")
    for I in range(0, 0x120):
        a = tb + I * 0x40
        w0, w4, w8, wc = r32(a), r32(a + 4), r32(a + 8), r32(a + 0xC)
        h1c = r16(a + 0x1C)
        if w0 == 0 and w4 == 0 and w8 == 0 and wc == 0:
            continue
        print("  %02X  0x%08X  0x%08X 0x%08X 0x%08X 0x%08X %s" %
              (I, a, w0, w4, w8, wc, h1c))
print()
print("=== 5. 表头（base+0..0x40 逐字） ===")
if tb:
    for off in range(0, 0x40, 4):
        print("  base+0x%02X = 0x%08X" % (off, r32(tb + off)))
print()
print("=== 6. GIC 窗口 0xF8100000 ===")
for off in (0x000, 0x004, 0x100, 0x104, 0x108, 0x10C, 0x110, 0x114, 0x118):
    print("  [0xF8100%03X] = 0x%08X" % (off, r32(0xF8100000 + off)))
print()
print("=== 7. 设备清单里 base=0xF8100000 的是哪个驱动 ===")
for d in c.router.devices:
    if d.base == 0xF8100000:
        print("  %s  base=0x%08X size=0x%X class=%s" % (d.name, d.base, d.size, type(d).__name__))
