
"""找 0x02518700（通道接收）的调用者，定位按键输入路径。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
tgt=0x02518700
hits=[]
for a in range(BASE,BASE+N-4,4):
    w=struct.unpack_from("<I",IMG,a-BASE)[0]
    if (w & 0x0F000000)!=0x0B000000: continue   # BL
    if (w & 0xF0000000)!=0xEB000000: continue
    off=w & 0xFFFFFF
    if off & 0x800000: off -= 0x1000000
    if a+8+off*4==tgt: hits.append(a)
print("调用 0x02518700 的点：%d 个"%len(hits))
for h in hits[:12]: print("   0x%08X"%h)
if hits:
    a=hits[0]
    o=[]
    for i in md.disasm(bytes(IMG[a-0x40-BASE:a+0x20-BASE]),a-0x40):
        o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    print("")
    print("=== 第一个调用点附近 ===")
    print("\n".join(o))
