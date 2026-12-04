
import sys
sys.path.insert(0,r"_analysis")
from p6_lib import *
tg=[0x24C5388,0x24C53A0,0x24C53B4]
out={t:[] for t in tg}
for a in range(BASE+0x300, END-4, 4):
    w=u32(a)
    if (w & 0x0F000000)==0x0B000000:
        imm=w&0xFFFFFF
        if imm&0x800000: imm-=0x1000000
        t=(a+8+(imm<<2))&0xFFFFFFFF
        if t in out: out[t].append(a)
for t in tg:
    print("%08X callers: %s"%(t,["%08X"%x for x in out[t][:12]]))
print()
a=out[0x24C5388][0] if out[0x24C5388] else None
if a:
    print("=== context of trigger-start call @%08X ==="%a)
    show(a-0x40,0x60)
