# -*- coding: utf-8 -*-
"""A-1a 第 3 步：0x02151BAC 公共 IRQ 处理函数全文 + 记录字段用法。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import a1a_lib as L

print("=== 0x02151BAC .. 0x02151E60 ===")
L.show(0x02151BAC, 172)

print()
print("=== 该函数内所有 ldr/str 的立即数偏移（找记录字段与全局） ===")
for addr, hx, mn, ops, ins in L.dis(0x02151BAC, 200):
    if mn in ("ldr", "str", "ldrh", "strh", "ldrb", "strb") and "#0x" in ops:
        print("  %08X  %-6s %s" % (addr, mn, ops))
