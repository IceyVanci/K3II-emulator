
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=80):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
print("=== 等待循环候选 0x0212AB20..0x0212ABA0 ===")
print("\n".join(dis(0x0212AB20,0x80)))
print("")
print("=== 0x02151F90..0x02152060 ===")
print("\n".join(dis(0x02151F90,0xD0)))
