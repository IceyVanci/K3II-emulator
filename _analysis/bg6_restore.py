
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=90):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
print("=== 上下文恢复 0x02151A5C..0x02151B10 ===")
print("\n".join(dis(0x02151A5C,0xC0)))
print("")
print("=== 0x022EC2A0..0x022EC310 ===")
print("\n".join(dis(0x022EC2A0,0x70)))
