
import struct, sys
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(IMG)
def sext(v,b):
    return v-(1<<b) if v&(1<<(b-1)) else v
# find ARM BL / B to targets of interest
targets=[0x022ED46C,0x022ED748]
sites=[]
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if (w>>28)==0xF: continue
    kind=(w>>25)&7
    if kind in (0b100,0b101):
        imm=sext(w&0xFFFFFF,24)<<2
        t=BASE+o+8+imm
        if t in targets: sites.append((BASE+o,"ARM",("BL" if kind==0b101 else "B"),t))
# thumb BL/BL(B.W) scan for 32-bit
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
    if t in targets: sites.append((BASE+o,"THUMB","BL",t))
print("call sites to main-init/return: %d"%len(sites))
for s in sites: print("   0x%08X %s %s -> 0x%08X"%s)
print("")
def dis(mode,start,nb):
    md=Cs(CS_ARCH_ARM,CS_MODE_ARM if mode=="ARM" else CS_MODE_THUMB)
    code=bytes(IMG[start-BASE:start-BASE+nb])
    out=[]
    for i in md.disasm(code,start):
        out.append("  0x%08X  %-8s %s %s"%(i.address,i.mnemonic,i.op_str,""))
    return out
for a,mode,k,t in sites[:3]:
    print("=== context around 0x%08X (%s) ==="%(a,mode))
    s=max(BASE+2,a-0x120)
    print("\n".join(dis(mode,s,a-s+0x140)))
    print("")
