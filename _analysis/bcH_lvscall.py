
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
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
c=callers(0x02672CE0)
print("callers of LVS init 0x02672CE0: %d"%len(c))
for a in c[:6]:
    print("--- site 0x%08X ---"%a)
    s=a-0x40
    for i in md.disasm(bytes(IMG[s-BASE:s-BASE+0x60]),s):
        mark="  <<<" if i.address==a else ""
        print("   0x%08X  %-8s %s%s"%(i.address,i.mnemonic,i.op_str,mark))
    print("")
