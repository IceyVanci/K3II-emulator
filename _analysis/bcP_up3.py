
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
TERM=("pop","bx")
def is_term(i):
    if i.mnemonic=="pop" and "pc" in i.op_str: return True
    if i.mnemonic=="bx" and "lr" in i.op_str: return True
    return False
def fnstart(site,span=0x4000):
    best=None
    for a in range(max(BASE,site-span),site,4):
        w=img32(a)
        if w is None: continue
        if (w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000)==0: continue   # must save lr
        if (w & 0xFFFF0000)!=0xE92D0000: continue
        ok=True
        for i in md.disasm(bytes(IMG[a-BASE:site+8-BASE]),a):
            if i.address>=site: break
            if is_term(i): ok=False; break
        if ok: best=a
    return best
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
cur=0x026737A4
seen=set()
for depth in range(5):
    f=fnstart(cur)
    if not f: print("depth %d: site 0x%08X no fn"%(depth,cur)); break
    print("depth %d: site 0x%08X  fn=0x%08X  span=0x%X"%(depth,cur,f,cur-f))
    c=callers(f)
    print("        callers=%d %s"%(len(c),", ".join("0x%08X"%x for x in c[:6])))
    print("        head: "+" | ".join("%s %s"%(i.mnemonic,i.op_str) for i in list(md.disasm(bytes(IMG[f-BASE:f-BASE+0x20]),f))[:8]))
    if not c or f in seen: break
    seen.add(f); cur=c[0]
