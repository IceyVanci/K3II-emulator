
# -*- coding: utf-8 -*-
"""m15_r10b —— 0x024F3AD8 所在函数：入口、对象字段用法、以及它由谁调用。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
T=0x024F3AD8
start=None
for k in range(0,0x400,4):
    w=struct.unpack_from("<I", IMG, T-k-BASE)[0]
    if (w & 0xFFFF4000)==0xE92D4000:
        start=T-k; break
print("所在函数起点：0x%08X（距调用点 0x%X）" % (start, T-start))
print()
for i in md.disasm(bytes(IMG[start-BASE:start+0xC0-BASE]), start):
    mark = "   <<< 调 layer_upload" if i.address==0x024F3AD8 else ""
    print("  0x%08X  %-8s %s%s" % (i.address,i.mnemonic,i.op_str,mark))
print()
# 谁 bl 到这个起点
callers=[]
for a in range(0x02000000, 0x02000000+N-4, 4):
    w=struct.unpack_from("<I", IMG, a-BASE)[0]
    if (w & 0xFF000000)==0xEB000000:
        imm=w & 0xFFFFFF
        if imm & 0x800000: imm-=0x1000000
        if a+8+imm*4==start: callers.append(a)
print("bl -> 0x%08X 的调用者：%d 个  %s" % (start, len(callers), " ".join("0x%08X"%c for c in callers[:8])))
lits=[a for a in range(0x02000000, 0x02000000+N-4, 4) if struct.unpack_from("<I", IMG, a-BASE)[0]==start]
print("字面量 == 起点：%d 个  %s" % (len(lits), " ".join("0x%08X"%x for x in lits[:8])))
