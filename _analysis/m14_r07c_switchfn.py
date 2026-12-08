
# -*- coding: utf-8 -*-
"""m14_r07c —— 0x0213EE98 所在函数（切换块）的边界与门禁。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
T=0x0213EE98
start=None
for k in range(0,0x300,4):
    w=struct.unpack_from("<I", IMG, T-k-BASE)[0]
    if (w & 0xFFFF4000)==0xE92D4000:
        start=T-k; break
print("切换块所在函数起点：0x%08X（距 0x%08X 有 0x%X 字节）" % (start or 0, T, T-(start or T)))
print()
for i in md.disasm(bytes(IMG[start-BASE:T-BASE+0x28]), start):
    mark = "   <<< 切换块" if i.address==T else ""
    print("  0x%08X  %-8s %s%s" % (i.address,i.mnemonic,i.op_str,mark))
