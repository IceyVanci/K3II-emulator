
import sys,struct
sys.path.insert(0,r"_analysis")
from p6_lib import *
def callers(targets):
    out={t:[] for t in targets}
    for a in range(BASE+0x300, END-4, 4):
        w=u32(a)
        if (w & 0x0F000000)==0x0B000000:  # BL
            imm=w&0xFFFFFF
            if imm & 0x800000: imm-=0x1000000
            t=(a+8+(imm<<2))&0xFFFFFFFF
            if t in out: out[t].append(("bl",a))
        if (w & 0x0E000000)==0x0A000000:  # B
            imm=w&0xFFFFFF
            if imm & 0x800000: imm-=0x1000000
            t=(a+8+(imm<<2))&0xFFFFFFFF
            if t in out: out[t].append(("b",a))
    for a in range(BASE, END-4, 4):
        v=u32(a)
        if v in out: out[v].append(("ptr",a))
    return out
tg=[0x24C53D0,0x24C5308,0x24C5DB0,0x24C5484,0x24C586C,0x24C5898,0x24C58C0,0x24C5608,0x24C57EC]
c=callers(tg)
for t in tg:
    print("%08X : %d refs"%(t,len(c[t])))
    for k,a in c[t][:14]: print("      %s @ %08X"%(k,a))
