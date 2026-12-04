
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(IMG)
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
def dis(start,nb,maxn=200):
    code=bytes(IMG[start-BASE:start-BASE+nb])
    out=[]
    for i in md.disasm(code,start):
        out.append("    0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
print("=== orchestrator region 0x022ED900..0x022EDA00 ===")
print("\n".join(dis(0x022ED900,0x100)))
print("")
def litrefs(val):
    out=[]
    for a in (val, val-1, val|1):
        needle=struct.pack("<I",a)
        i=0
        while True:
            j=IMG.find(needle,i)
            if j<0: break
            out.append((BASE+j,a)); i=j+1
    return out
for v in [0x022ED700,0x022ED754,0x022ED77C,0x022ED66C,0x022ED984,0x022ED990]:
    r=litrefs(v)
    print("literal refs to 0x%08X: %d  %s"%(v,len(r),", ".join("0x%08X(=0x%08X)"%(a,b) for a,b in r[:8])))
