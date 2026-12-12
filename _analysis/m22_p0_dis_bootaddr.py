# -*- coding: utf-8 -*-
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
BASE = 0x02000000
def dis(addr, n=24):
    off = addr - BASE
    print("== 0x%08X (off 0x%X) 长度 %d ==" % (addr, off, n))
    for i, ins in enumerate(md.disasm(img[off:off + n * 4], addr)):
        if i >= n: break
        print("  0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
for a in (0x02008540, 0x02122A20, 0x022E6810, 0x02820CD0):
    dis(a, 20)
    print()
print("镜像长度 0x%X（= %d 字节）" % (len(img), len(img)))
