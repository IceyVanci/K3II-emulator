
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=70):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
print("=== 轮询 0xD0002054 的代码 0x02703B90..0x02703C30 ===")
print("\n".join(dis(0x02703B90,0xA0)))
print("")
print("=== 0xC0001F50 读点 0x02519020..0x02519060 ===")
print("\n".join(dis(0x02519020,0x50)))
