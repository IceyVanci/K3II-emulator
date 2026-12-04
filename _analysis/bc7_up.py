
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=70):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
# nearest prologue before 0x02674160
best=None
for a in range(0x02673000,0x02674164,4):
    w=img32(a)
    if w is None: continue
    if (w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000)!=0:
        ins=list(md.disasm(bytes(IMG[a-BASE:a-BASE+0x600]),a))
        if 0x02674160 in set(i.address for i in ins): best=a
print("fn start for 0x02674160: 0x%08X"%(best or 0))
print("")
print("=== around 0x02674160 ===")
print("\n".join(dis(0x02674130,0x60)))
print("")
if best:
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
    c=callers(best)
    print("callers of fn 0x%08X: %d %s"%(best,len(c),", ".join("0x%08X"%x for x in c[:10])))
