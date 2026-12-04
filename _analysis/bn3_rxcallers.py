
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
for t,name in [(0x026CA4FC,"读 ch2 数据寄存器"),(0x026CA50C,"读 ch2 状态位8"),
               (0x026CA96C,"读 +0x24 bit1"),(0x026CA97C,"读 +0x24 bit2"),(0x026CA98C,"读 +0x24 bit3")]:
    c=callers(t)
    print("0x%08X (%s) 调用者 %d: %s"%(t,name,len(c),", ".join("0x%08X"%x for x in c[:10])))
print("")
def dis(start,nb,maxn=45):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
c=callers(0x026CA4FC)
if c:
    s=max(BASE,c[0]-0x30)
    print("=== 读 ch2 数据的调用点 0x%08X 上下文 ==="%c[0])
    print("\n".join(dis(s,0x70)))
