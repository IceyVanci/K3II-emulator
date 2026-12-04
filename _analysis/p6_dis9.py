
import sys; sys.path.insert(0,r"_analysis")
from p6_lib import *
print("=== 0x24C4950..0x24C49A0 (code executed during boot) ===")
show(0x24C4940,0x70)
def callers(targets):
    out={t:[] for t in targets}
    for a in range(BASE+0x300, END-4, 4):
        w=u32(a)
        if (w & 0x0F000000)==0x0B000000:
            imm=w&0xFFFFFF
            if imm&0x800000: imm-=0x1000000
            t=(a+8+(imm<<2))&0xFFFFFFFF
            if t in out: out[t].append(("bl",a))
    for a in range(BASE, END-4, 4):
        v=u32(a)
        if v in out: out[v].append(("ptr",a))
    return out
c=callers([0x26C2550])
print("\n=== refs to 0x26C2550 ===")
for k,a in c[0x26C2550][:20]: print("   %s @ %08X"%(k,a))
