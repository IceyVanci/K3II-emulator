# -*- coding: utf-8 -*-
"""A-1a 第 4 步：C 层分派器 0x02127F00。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import a1a_lib as L

print("=== 0x02127F00 起 ===")
L.show(0x02127F00, 120)
print()
print("=== 该函数内 ldr/str 立即数偏移 ===")
for addr, hx, mn, ops, ins in L.dis(0x02127F00, 160):
    if mn in ("ldr", "str", "ldrh", "strh", "ldrb", "strb") and "[r" in ops:
        print("  %08X  %-6s %s" % (addr, mn, ops))
print()
print("=== 它的字面量池（0x02127F00..0x02128400 里 0x40xxx/0x4xxxx 值） ===")
for a in range(0x02127F00, 0x02128500, 4):
    v = L.rd32(a)
    if 0x40000000 <= v <= 0x50000000:
        print("  %08X = 0x%08X" % (a, v))
