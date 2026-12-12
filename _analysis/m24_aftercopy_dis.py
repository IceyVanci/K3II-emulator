# -*- coding: utf-8 -*-
"""第二核在 16 KiB 拷贝之后调用 0x020B4CD0 —— 它是什么？"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
img = open("_analysis/p0_image.bin", "rb").read(); BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.skipdata = True
for lo, n in ((0x020B4CD0, 34), (0x020214FC, 26)):
    print("== 0x%08X ==" % lo)
    for i, ins in enumerate(md.disasm(img[lo-BASE:lo-BASE+n*4], lo)):
        print("  0x%08X  %-7s %s" % (ins.address, ins.mnemonic, ins.op_str))
        if i >= n-1: break
    print()
