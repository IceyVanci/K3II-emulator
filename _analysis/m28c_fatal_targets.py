# -*- coding: utf-8 -*-
"""E46c：pabt -> 0x020B5284 与 reset/svc 的三个目标（0x020B526C/0x020B5278/0x020B5284）是什么。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin", "rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for va, label in ((0x020B526C, "Reset/SVC 家族 #1"), (0x020B5278, "SVC 家族 #2"), (0x020B5284, "**PrefetchAbort 家族 #3**")):
    print("\n=== 0x%08X  %s ===" % (va, label))
    code = img[va - BASE: va - BASE + 0x60]
    n = 0
    for i in md.disasm(code, va):
        print("   0x%08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
        n += 1
        if n >= 20: break
