# -*- coding: utf-8 -*-
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
img = open("_analysis/p0_image.bin", "rb").read(); BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.skipdata = True
lo = 0x0203E730
for i, ins in enumerate(md.disasm(img[lo-BASE:lo-BASE+0x100], lo)):
    print("0x%08X  %-7s %s" % (ins.address, ins.mnemonic, ins.op_str))
    if i > 60: break
