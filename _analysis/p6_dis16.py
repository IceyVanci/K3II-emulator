
import sys; sys.path.insert(0,r"_analysis")
from p6_lib import *
print("=== 0x24E8300..0x24E8380 (boot-time IO_PRO accessor) ===")
show(0x24E8300,0x80)
print()
def refs_to(targets):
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
for t in (0x266A4D0,0x266A4D4):
    r=refs_to([t])
    print("refs to %08X: %s"%(t,["%s@%08X"%(k,a) for k,a in r[t][:10]]))
print()
print("=== 0x266A4D0 head ===")
show(0x266A4D0,0x40)
