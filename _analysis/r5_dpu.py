# -*- coding: utf-8 -*-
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
dump(0x024F366C, 0x024F37D0, "DPU 主寄存器组函数 0x024F366C 开头")
