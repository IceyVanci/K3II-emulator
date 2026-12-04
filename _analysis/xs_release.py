# -*- coding: utf-8 -*-
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(lo, hi, label):
    print("=" * 74); print(label); print("=" * 74)
    off = lo - BASE
    for ins in md.disasm(data[off:off + (hi - lo)], lo):
        print("  0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
dump(0x022EC3A0, 0x022EC420, "A9 释放第二核的例程 0x022EC3A0 起")
print()
print("== 0xFFFB0010 / 0xFFFB0000 作为字面量出现的位置（全镜像）==")
for v in (0xFFFB0010, 0xFFFB0000, 0xFFFB0008, 0xFFFB000C, 0xFFFB0004):
    pat = struct.pack("<I", v)
    offs, i = [], data.find(pat)
    while i != -1:
        offs.append(BASE+i); i = data.find(pat, i+1)
    print("  0x%08X : %d 处 %s" % (v, len(offs), ["0x%08X" % a for a in offs[:10]]))
