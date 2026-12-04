# -*- coding: utf-8 -*-
"""s1_dis2: disassemble range -> utf-8 file."""
import sys
from capstone import *
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
lo = int(sys.argv[1], 0); hi = int(sys.argv[2], 0); out = sys.argv[3]
with open(out, "w", encoding="utf-8") as f:
    for i in md.disasm(data[lo-BASE:hi-BASE], lo):
        f.write("  0x%08X: %-8s %s\n" % (i.address, i.mnemonic, i.op_str))
print(out, "written")
