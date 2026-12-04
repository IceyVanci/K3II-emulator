
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(IMG)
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
for t in [0x022ED700,0x022ED754,0x022ED77C,0x022ED66C,0x022ED43C,0x022ED46C,0x022ED6D4]:
    c=callers(t)
    print("callers of 0x%08X: %d  %s"%(t,len(c),", ".join("0x%08X"%x for x in c[:8])))
print("")
def dis(start,nb,maxn=30):
    md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
    code=bytes(IMG[start-BASE:start-BASE+nb])
    out=[]
    for i in md.disasm(code,start):
        out.append("    0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
for g in [0x2308980,0x275af0c,0x22f6fb0,0x276b478,0x24fbfe0,0x270d180,0x2733124,0x276b33c]:
    print("getter 0x%08X:"%g)
    print("\n".join(dis(g,0x30)))
