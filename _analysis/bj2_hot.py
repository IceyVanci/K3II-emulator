
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=70):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
print("=== 热点 0x024E1040..0x024E10A0 ===")
print("\n".join(dis(0x024E1040,0x60)))
print("")
print("=== 热点 0x024E11A0..0x024E1200 ===")
print("\n".join(dis(0x024E11A0,0x60)))
print("")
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
for t in (0x024F405C,):
    print("callers of 0x%08X: %s"%(t,", ".join("0x%08X"%x for x in callers(t)[:8]) or "0"))
# 找 0x024F405C 所在函数起点
best=None
for a in range(0x024F3E00,0x024F405C,4):
    w=img32(a)
    if w is None: continue
    if (w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000)!=0:
        ins=list(md.disasm(bytes(IMG[a-BASE:0x024F4060-BASE]),a))
        if 0x024F405C in set(i.address for i in ins): best=a
print("0x024F405C 所在函数起点 = 0x%08X"%(best or 0))
if best:
    print("callers of fn 0x%08X: %s"%(best,", ".join("0x%08X"%x for x in callers(best)[:8]) or "0"))
