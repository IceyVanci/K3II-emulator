
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def dis(mode,start,nb,maxn=400):
    md=Cs(CS_ARCH_ARM,CS_MODE_ARM if mode=="ARM" else CS_MODE_THUMB)
    code=bytes(IMG[start-BASE:start-BASE+nb])
    out=[]
    for i in md.disasm(code,start):
        out.append((i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
print("=== phase fn 0x022ED754 ===")
for a,m,o in dis("ARM",0x022ED754,0x120):
    print("  0x%08X  %-8s %s"%(a,m,o))
