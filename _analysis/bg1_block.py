
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=90):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
for lbl,a in [("block_prim 0x0213F3D8",0x0213F3D8),("generic_wake 0x0213F068",0x0213F068)]:
    print("=== %s ==="%lbl)
    print("\n".join(dis(a,0x100)))
    print("")
