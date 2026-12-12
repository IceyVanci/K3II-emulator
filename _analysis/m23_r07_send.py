# -*- coding: utf-8 -*-
"""R07 起步：折叠提交之后那 13 字节发给了谁（0x0209CC4C 之后）。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
IMG = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True

def dis(lo, n=48):
    off = lo - BASE
    print("== 0x%08X ==" % lo)
    for ins in md.disasm(IMG[off:off + n * 4], lo):
        print("  0x%08X  %-7s %s" % (ins.address, ins.mnemonic, ins.op_str))

dis(0x0209CC20, 44)
