# -*- coding: utf-8 -*-
"""R07：0x0209CC60 那次发送（0x02035250）的参数与实现。"""
import os, struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
IMG = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.skipdata = True

def u32(a):
    return struct.unpack_from("<I", IMG, a - BASE)[0]

def dis(lo, n=40):
    print("== 0x%08X ==" % lo)
    off = lo - BASE
    for ins in md.disasm(IMG[off:off + n * 4], lo):
        print("  0x%08X  %-7s %s" % (ins.address, ins.mnemonic, ins.op_str))

lit = 0x0209CC54 + 8 + 0x254
print("r1 字面量 @0x%08X = 0x%08X (%d)" % (lit, u32(lit), u32(lit)))
dis(0x02035250, 30)
print()
dis(0x02035200, 20)
