
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=50):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
for lbl,a in [("读 ch2 +0x00/+0x01 @0x026CA500",0x026CA4F0),
              ("@0x026CA730",0x026CA720),
              ("@0x026CA850",0x026CA840),
              ("@0x026CA970",0x026CA960),
              ("@0x026CAAC0",0x026CAAB0)]:
    print("=== %s ==="%lbl)
    print("\n".join(dis(a,0x40)))
    print("")
