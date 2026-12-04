
# -*- coding: utf-8 -*-
"""A-1：IRQ 表 +4 字段指向的函数是什么（纯静态，不跑仿真）。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG = open("_analysis/p0_image.bin", "rb").read()
B = 0x02000000
def u32(a):
    o = a - B
    return int.from_bytes(IMG[o:o+4], "little") if 0 <= o < len(IMG)-4 else None
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for t in (0x022F321C, 0x022F323C, 0x022F33BC, 0x022F33DC):
    print("--- 0x%08X ---" % t)
    n = 0
    for i in md.disasm(bytes(IMG[t-B:t-B+0x40]), t):
        lit = ""
        if "[pc," in i.op_str:
            try:
                dd = int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"), 16)
                va = i.address + 8 + (dd if dd < 0x800 else dd - 0x1000)
                lit = "   ; [0x%08X]=0x%08X" % (va, u32(va))
            except Exception: pass
        print("   0x%08X  %-8s %s%s" % (i.address, i.mnemonic, i.op_str, lit)); n += 1
        if n >= 8: break
    print()
