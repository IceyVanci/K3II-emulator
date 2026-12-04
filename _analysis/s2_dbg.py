# -*- coding: utf-8 -*-
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for a in (0x02152030,0x02152034,0x02152038,0x0215203C,0x02152040):
    w=struct.unpack_from("<I",IMG,a-BASE)[0]
    print("  0x%08X  0x%08X"%(a,w))
md2=Cs(CS_ARCH_THUMB,CS_MODE_THUMB)
print("\n--- 按 Thumb 解 0x02152020 ---")
for ins in md2.disasm(IMG[0x02152020-BASE:0x02152060-BASE],0x02152020):
    print("  0x%08X  %-8s %s"%(ins.address,ins.mnemonic,ins.op_str))
print("\n--- 该处附近 32 字节原始 ---")
print("  ", IMG[0x02152018-BASE:0x02152058-BASE].hex())
