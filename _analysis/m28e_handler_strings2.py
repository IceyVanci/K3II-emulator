# -*- coding: utf-8 -*-
"""E46e：三个异常处理器传给 0x02027610 的格式串（地址按 capstone 的 add r0,pc,#imm 手算）。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
img = open("_analysis/p0_image.bin", "rb").read()
BASE = 0x02000000
def cstr(va, n=120):
    b = img[va - BASE: va - BASE + n]
    return b.split(b"\x00")[0].decode("latin-1")
for va, name in ((0x020B52F4, "Reset 家族"), (0x020B5324, "SVC 家族"), (0x020B534C, "**PrefetchAbort 家族**")):
    print("%-22s 0x%08X : %r" % (name, va, cstr(va)))
print()
# 顺带看看 0x02027610 是什么（前 12 条）
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("=== 0x02027610（三个处理器都跳到这里）前 12 条 ===")
n = 0
for i in md.disasm(img[0x02027610 - BASE: 0x02027610 - BASE + 0x40], 0x02027610):
    print("   0x%08X  %-8s %s" % (i.address, i.mnemonic, i.op_str)); n += 1
    if n >= 12: break
