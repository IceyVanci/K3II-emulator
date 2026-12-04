
"""把 0x024F3B90-0x024F3C24 当字面量池逐字解析。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 字面量池 0x024F3B90 - 0x024F3C24 ===")
for a in range(0x024F3B90,0x024F3C24,4):
    v=u32(a)
    tag=""
    if 0x02000000<=v<0x03000000: tag="  <- 镜像内地址"
    if 0x20000000<=v<0x40000000: tag="  <- 外设"
    if 0x40000000<=v<0x50000000: tag="  <- RAM/表"
    print("  0x%08X: 0x%08X%s"%(a,v,tag))
print("")
print("=== 谁是 0x024F3C20 的调用者（静态 BL）===")
target=0x024F3C20
import struct
# BL 指令编码：cond 1011 L imm24，目标 = pc+8+sext(imm24<<2)
hits=[]
for a in range(BASE, BASE+len(IMG)-4, 4):
    w=u32(a)
    if (w>>24)&0x0F == 0x0B:  # BL
        imm=w & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        tgt=a+8+(imm<<2)
        if tgt==target:
            hits.append(a)
print("  直接 BL 调用者: %s"%(", ".join("0x%08X"%h for h in hits[:20]) or "无"))
print("  共 %d 处"%len(hits))
