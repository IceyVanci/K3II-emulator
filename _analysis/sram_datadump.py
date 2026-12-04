# -*- coding: utf-8 -*-
"""sram_datadump.py - 转储 0x0010xxxx RAM 数据段 (镜像内源) 并标注指针。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB
IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read()
def u32(a):
    o=a-BASE
    return int.from_bytes(data[o:o+4],"little") if 0<=o<len(data)-3 else None
def u16(a):
    o=a-BASE
    return int.from_bytes(data[o:o+2],"little")

SEG=[("S1",0x020D91DC,0x020D9A70,0x00102800),
     ("S2",0x020D9A70,0x020D9B64,0x00103094),
     ("S3",0x020D9B64,0x020DA4DC,0x00103188)]
def ann(v):
    if v is None: return ""
    if 0x00102800<=v<0x00103094: return "<-S1+0x%X"%(v-0x00102800)
    if 0x00103094<=v<0x00103188: return "<-S2+0x%X"%(v-0x00103094)
    if 0x00103188<=v<0x00103B00: return "<-S3+0x%X"%(v-0x00103188)
    if 0x01000000<=v<0x01010000: return "SRAM(blob?)"
    if 0x02000000<=v<0x0300F000: return "IMAGE"
    if 0x40000000<=v<0x40200000: return "MMIO4000"
    if v<0x1000: return "small"
    return ""
for nm,s,e,dst in SEG:
    print("\n===== %s image 0x%08X..0x%08X -> ram 0x%08X =====" % (nm,s,e,dst))
    for a in range(s,e,4):
        v=u32(a)
        a2=ann(v)
        print("  +%04X 0x%08X  %08X  %s" % (a-s, a, v or 0, a2))

# 检查 S2/S3 是否为 Thumb 代码
print("\n===== S2 (0x00103094) 按 Thumb 反汇编 =====")
mdT=Cs(CS_ARCH_ARM, CS_MODE_THUMB); mdT.detail=True
a=0x020D9A70
while a < 0x020D9B64:
    g=list(mdT.disasm(data[a-BASE:a-BASE+2], 0x00103094+(a-0x020D9A70), count=1))
    if g: print("  0x%08X %-8s %s" % (g[0].address, g[0].mnemonic, g[0].op_str))
    else: print("  0x%08X ????" % (0x00103094+(a-0x020D9A70)))
    a+=2
