
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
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
def fnstart(site,back=0x3000):
    best=None
    for a in range(site-back,site,4):
        if a<BASE: continue
        w=img32(a)
        if w is None: continue
        if (w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000)!=0:
            ins=list(md.disasm(bytes(IMG[a-BASE:site+8-BASE]),a))
            if site in set(i.address for i in ins): best=a
    return best
s=fnstart(0x026627CC)
print("LVS ctor-ish fn start: 0x%08X"%(s or 0))
if s:
    c=callers(s)
    print("callers: %d  %s"%(len(c),", ".join("0x%08X"%x for x in c[:12])))
    print("")
    print("=== head of 0x%08X ==="%s)
    for i in md.disasm(bytes(IMG[s-BASE:s-BASE+0x60]),s):
        print("   0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
