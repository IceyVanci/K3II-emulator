# -*- coding: utf-8 -*-
"""R-14：A9 侧那个引用 0xCB000000 / 0x30030000 的例程在干什么（0x022FF040 附近）。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(lo, hi, label):
    print("=" * 74); print(label); print("=" * 74)
    off = lo - BASE
    for ins in md.disasm(data[off:off+(hi-lo)], lo):
        print("   0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
dump(0x022FF030, 0x022FF0B0, "第一处（引 0x30030000）")
dump(0x022FF3B0, 0x022FF3F0, "第二处（引 0xCB000000）")
