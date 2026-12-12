# -*- coding: utf-8 -*-
"""0x0100F3A8 在镜像里的本体（源 = 0x020DAC60 + (0x0100F3A8-0x01002400)），看它怎么跳进 ITCM。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
img = open("_analysis/p0_image.bin", "rb").read(); BASE = 0x02000000
SRC = 0x020DAC60 + (0x0100F3A8 - 0x01002400)
print("映射到镜像 0x%08X" % SRC)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.skipdata = True
for i, ins in enumerate(md.disasm(img[SRC-BASE:SRC-BASE+0x60], SRC)):
    print("0x%08X (运行时 0x%08X)  %-7s %s"
          % (ins.address, 0x0100F3A8 + (ins.address - SRC), ins.mnemonic, ins.op_str))
    if i > 18: break
