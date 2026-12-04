
import struct, re
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
mdA=Cs(CS_ARCH_ARM,CS_MODE_ARM)
mdT=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
def callers(tgt):
    out=[]
    for o in range(0,N-3,4):
        w=struct.unpack_from("<I",IMG,o)[0]
        if (w>>28)!=0xF:
            k=(w>>25)&7
            if k in (0b100,0b101):
                t=BASE+o+8+(sext(w&0xFFFFFF,24)<<2)
                if t==tgt: out.append((BASE+o,"ARM"))
    for o in range(0,N-3,2):
        h=struct.unpack_from("<H",IMG,o)[0]
        if (h&0xF800)!=0xF000: continue
        h2=struct.unpack_from("<H",IMG,o+2)[0]
        if (h2&0xD000)!=0xD000: continue
        S=(h>>10)&1; imm10=h&0x3FF
        J1=(h2>>13)&1; J2=(h2>>11)&1; imm11=h2&0x7FF
        I1=1-(J1^S); I2=1-(J2^S)
        off=(S<<24)|(I1<<23)|(I2<<22)|(imm10<<12)|(imm11<<1)
        off=sext(off,25)
        t=(BASE+o+4+off)&0xFFFFFFFF
        if t==tgt: out.append((BASE+o,"THUMB"))
    return out
for t in [0x02665840,0x026657FC,0x02665850,0x02714F98]:
    c=callers(t)
    print("callers of 0x%08X : %d"%(t,len(c)))
    for a,m in c[:10]: print("     0x%08X %s"%(a,m))
print("")
def disT(start,nb,maxn=40):
    out=[]
    for i in mdT.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("     0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
def disA(start,nb,maxn=40):
    out=[]
    for i in mdA.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("     0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
print("=== around 0x02665840 (thunk target) ===")
print("\n".join(disT(0x02665820,0x50)))
print("")
print("=== 0x02665840 ARM? ===")
print("\n".join(disA(0x02665840,0x40)))
