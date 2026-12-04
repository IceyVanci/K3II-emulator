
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
def fnstart(site,span=0x2000):
    best=None
    for a in range(max(BASE,site-span),site,4):
        w=img32(a)
        if w is None: continue
        if (w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000)!=0:
            ins=list(md.disasm(bytes(IMG[a-BASE:site+8-BASE]),a))
            if site in set(i.address for i in ins): best=a
    return best
cur=0x026737A4
for depth in range(4):
    f=fnstart(cur)
    if not f:
        print("depth %d: site 0x%08X -> no fn start found"%(depth,cur)); break
    c=callers(f)
    print("depth %d: site 0x%08X  fn=0x%08X  callers=%d  %s"%(depth,cur,f,len(c),", ".join("0x%08X"%x for x in c[:8])))
    print("        head: "+" | ".join("%s %s"%(i.mnemonic,i.op_str) for i in list(md.disasm(bytes(IMG[f-BASE:f-BASE+0x1C]),f))))
    if not c: break
    cur=c[0]
