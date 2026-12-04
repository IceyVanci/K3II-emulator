
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=50):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
print("=== slot68 main 0x026743B0 ===")
print("\n".join(dis(0x026743B0,0x80)))
print("")
print("=== 0x0267419C..0x02674230 (after the update call) ===")
print("\n".join(dis(0x0267419C,0x90)))
