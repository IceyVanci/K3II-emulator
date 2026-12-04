# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); mt = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
for lo, hi, label in ((0x020B51C0, 0x020B5270, "ARM 从 0x020B51C0"),
                      (0x020B51E0, 0x020B5230, "Thumb 从 0x020B51E0")):
    print("=" * 70); print(label); print("=" * 70)
    off = lo - BASE
    eng = md if "ARM" in label else mt
    for ins in eng.disasm(data[off:off+(hi-lo)], lo):
        mark = "  <<< 出错点" if ins.address == 0x020B51E4 else ""
        print("   0x%08X  %-10s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
