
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
print("=== 服务实现 0x0212A9C8 ===")
print("\n".join(dis(0x0212A9C8,0xC0)))
print("")
print("=== 邻居 0x0212A980..0x0212A9C8（已知 cond_and 在 0x0212A9AC）===")
print("\n".join(dis(0x0212A980,0x50)))
