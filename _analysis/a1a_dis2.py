# -*- coding: utf-8 -*-
"""A-1a 第 2 步：0x022EC29C 用的二级表全局 + 公共 IRQ 处理入口。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import a1a_lib as L

print("=== 1. 关键字面量 ===")
for a in (0x022EC30C, 0x022EC310, 0x022EC314):
    print("  %08X = 0x%08X" % (a, L.rd32(a)))

print()
print("=== 2. 谁引用 0x404A7A8C（0x022EC2A8 的 ldr 目标） ===")
for row in L.all_refs(0x404A7A8C):
    print("  ref @0x%08X  via %s  r%d" % (row[0], row[1], row[2]))
    for A, hx, mn, ops, ins in L.dis(row[0] - 8, 5):
        print("       %08X  %-8s %-7s %s" % (A, hx, mn, ops))

print()
print("=== 3. 谁引用 0x4030832C / 0x40308118 / 0x409F2808 ===")
for tgt in (0x4030832C, 0x40308118, 0x409F2808):
    rows = L.all_refs(tgt)
    print("  -- 0x%08X : %d 个引用点" % (tgt, len(rows)))
    for row in rows[:28]:
        print("     @0x%08X via %s r%d" % (row[0], row[1], row[2]))

print()
print("=== 4. 0x02151BAC 公共 IRQ 处理入口 ===")
L.show(0x02151BAC, 46)
