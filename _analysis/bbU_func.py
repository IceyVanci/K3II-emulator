
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
mdA=Cs(CS_ARCH_ARM,CS_MODE_ARM)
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
def dis(start,nb,maxn=60):
    out=[]
    for i in mdA.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("     0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
print("=== 0x026657C0..0x02665870 ===")
print("\n".join(dis(0x026657C0,0xB0)))
print("")
cands=[0x026657A8,0x02665600,0x02665000]
for c in cands:
    print("callers of 0x%08X: %s"%(c,", ".join("0x%08X"%x for x in callers(c)[:8])) or "0")
print("")
print("=== disasm 0x026657A8 ===")
print("\n".join(dis(0x026657A8,0x60)))
