# -*- coding: utf-8 -*-
"""A-1a 第 1 步：静态反汇编异常入口与 IRQ 分发链。

复现：
  $PY -u _analysis/a1a_dis1.py > _analysis/a1a_dis1.txt 2>&1
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import a1a_lib as L

print("=== 1. 向量表 0x02000000..0x0200003F ===")
L.show(0x02000000, 16)
print()
print("=== 2. 字面量池 0x02000040..0x0200009F（含可写槽 0x40/0x80/0x84） ===")
for a in range(0x02000040, 0x020000A0, 4):
    print("  %08X = 0x%08X" % (a, L.rd32(a)))
print()
print("=== 3. IRQ 跳板 0x02000044（由 0x02000018 的 B 跳进来） ===")
L.show(0x02000044, 17)
print()
print("=== 4. 各异常入口 ===")
for name, addr in [("Undef 0x022EC154", 0x022EC154),
                   ("SVC   0x022EC204", 0x022EC204),
                   ("PAbort 0x022EC27C", 0x022EC27C),
                   ("DAbort 0x022EC28C", 0x022EC28C),
                   ("IRQ靶 0x022EC29C", 0x022EC29C),
                   ("FIQ   0x022EC2C0", 0x022EC2C0)]:
    print("--- %s ---" % name)
    L.show(addr, 22)
    print()
