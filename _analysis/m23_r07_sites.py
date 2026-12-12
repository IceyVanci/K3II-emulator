# -*- coding: utf-8 -*-
"""R07 收尾：另外 5 处引用 0x40080020 的地方在读还是写？"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
IMG = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.skipdata = True

SITES = (0x020251E8, 0x02036B3C, 0x0207A458, 0x02517CC0, 0x02539364)
for site in SITES:
    lo = site - 24
    print("== 字面量 0x%08X 附近（0x%08X 起）==" % (site, lo))
    off = lo - BASE
    for ins in md.disasm(IMG[off:off + 16 * 4], lo):
        mark = "  <-- 字面量" if ins.address == site else ""
        print("  0x%08X  %-7s %-28s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
    print()
