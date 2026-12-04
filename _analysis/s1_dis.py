# -*- coding: utf-8 -*-
"""s1_dis: capstone ARM disassembly of image ranges."""
import sys
from capstone import *
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = True

def dis(lo, hi):
    code = data[lo-BASE:hi-BASE]
    for i in md.disasm(code, lo):
        print("  0x%08X: %-8s %s" % (i.address, i.mnemonic, i.op_str))

if __name__ == "__main__":
    a = int(sys.argv[1], 0)
    b = int(sys.argv[2], 0) if len(sys.argv) > 2 else a + 0x100
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
    code = data[a-BASE:b-BASE]
    c = 0
    for i in md.disasm(code, a):
        print("  0x%08X: %-8s %s" % (i.address, i.mnemonic, i.op_str))
        c += 1
        if c >= n: break
