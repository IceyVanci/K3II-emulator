# -*- coding: utf-8 -*-
"""R02 · 定点反汇编若干候选函数。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
IMG = os.path.join(HERE, "p0_image.bin"); BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
data = open(IMG, "rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

CANDS = [int(a, 16) for a in sys.argv[1:]] or [0x024E27D4]
N = 90

for s in CANDS:
    off = s - BASE
    print("\n" + "=" * 78)
    print("函数 0x%08X" % s)
    print("=" * 78)
    n = 0
    for i in md.disasm(data[off:off + N * 4], s):
        print("  0x%08X  %-9s %s" % (i.address, i.mnemonic, i.op_str))
        n += 1
        if i.mnemonic == "pop" and ", pc}" in i.op_str:
            break
        if i.mnemonic == "bx" and i.op_str == "lr" and n > 3:
            break
