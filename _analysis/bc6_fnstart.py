
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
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
# find ARM prologue before 0x0266774C
cands=[]
for a in range(0x02666000,0x02667750,4):
    w=img32(a)
    if w is None: continue
    if (w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000)!=0:
        cands.append((a,w))
print("prologue candidates (last 8):")
for a,w in cands[-8:]: print("   0x%08X 0x%08X"%(a,w))
# pick the nearest and check flow: disassemble from it, see if 0x0266774C is inside
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
best=None
for a,w in reversed(cands):
    ins=list(md.disasm(bytes(IMG[a-BASE:0x02667900-BASE]),a))
    addrs=set(i.address for i in ins)
    if 0x0266774C in addrs:
        best=a; break
print("")
print("function start containing 0x0266774C: 0x%08X"%(best or 0))
if best:
    c=callers(best)
    print("callers: %d  %s"%(len(c),", ".join("0x%08X"%x for x in c[:10])))
