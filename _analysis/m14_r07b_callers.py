
# -*- coding: utf-8 -*-
"""m14_r07b —— 谁调 0x0213EE98（调度切换点）？静态 bl 调用者 + 该函数开头 20 条。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
TARGET=0x0213EE98
callers=[]
for a in range(0x02000000, 0x02000000+N-4, 4):
    w=struct.unpack_from("<I", IMG, a-BASE)[0]
    if (w & 0xFF000000)==0xEB000000:
        imm=w & 0xFFFFFF
        if imm & 0x800000: imm-=0x1000000
        if a+8+imm*4 == TARGET: callers.append(a)
print("bl -> 0x%08X 的调用者：%d 个" % (TARGET, len(callers)))
print("  " + " ".join("0x%08X"%c for c in callers))
print()
print("=== 0x%08X 开头 ===" % TARGET)
for i in md.disasm(bytes(IMG[TARGET-BASE:TARGET-BASE+0x60]), TARGET):
    print("  0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
print()
for c in callers[:6]:
    print("=== 调用点 0x%08X 前 12 条 ===" % c)
    for i in md.disasm(bytes(IMG[c-0x30-BASE:c-BASE+4]), c-0x30):
        print("  0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
    print()
