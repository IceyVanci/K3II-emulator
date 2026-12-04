
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=45):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
for lbl,a in [("display arm 0x02714F18",0x02714F18),("display start-work 0x02714F54",0x02714F54)]:
    print("=== %s ==="%lbl)
    print("\n".join(dis(a,0xC0)))
    print("")
