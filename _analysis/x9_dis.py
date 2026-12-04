# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(lo, hi, label):
    print("=" * 72); print(label); print("=" * 72)
    off = lo - BASE
    for ins in md.disasm(data[off:off + (hi - lo)], lo):
        print("  0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
dump(0x0213F270, 0x0213F480, "A. 疑似「唤醒全部等待者」0x0213F270-0x0213F480")
dump(0x02136500, 0x02136740, "B. 状态设置/wake 处理 0x02136500-0x02136740")
