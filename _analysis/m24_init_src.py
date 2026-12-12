# -*- coding: utf-8 -*-
"""init 表的源内容是不是真代码？（0x020D91DC -> ITCM 0x00102800；0x020DAC60 -> 0x01002400）"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
img = open("_analysis/p0_image.bin", "rb").read(); BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.skipdata = True
for lo, note in ((0x020D91DC, "-> ITCM 0x00102800 (len 0x894)"),
                 (0x020DAC60, "-> 0x01002400 代码 SRAM (len 0xD898)"),
                 (0x020D541C, "-> 0x00000000 低 ITCM (len 0x3DC0)")):
    print("== 源 0x%08X %s ==" % (lo, note))
    for i, ins in enumerate(md.disasm(img[lo-BASE:lo-BASE+48], lo)):
        print("   0x%08X  %-7s %s" % (ins.address, ins.mnemonic, ins.op_str))
        if i >= 11: break
    print()
