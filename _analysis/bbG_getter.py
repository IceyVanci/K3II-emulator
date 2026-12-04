
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
def callers(tgt):
    out=[]
    for o in range(0,N-3,4):
        w=struct.unpack_from("<I",IMG,o)[0]
        if (w>>28)==0xF: continue
        k=(w>>25)&7
        if k in (0b100,0b101):
            t=BASE+o+8+(sext(w&0xFFFFFF,24)<<2)
            if t==tgt: out.append(BASE+o)
    return out
G=0x022ECFD8
c=callers(G)
print("callers of getter 0x%08X: %d"%(G,len(c)))
for a in c: print("   0x%08X"%a)
print("")
def dis(start,nb,maxn=24):
    code=bytes(IMG[start-BASE:start-BASE+nb])
    out=[]
    for i in md.disasm(code,start):
        out.append("      0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
for a in c:
    print("--- context at caller 0x%08X (start 0x%08X) ---"%(a,a-0x20 if a>=0x20 else a))
    print("\n".join(dis(max(BASE,a-0x20),0x60)))
    print("")
