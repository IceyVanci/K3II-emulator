
import sys
sys.path.insert(0,r"_analysis")
from p6_lib import *
# find stores with imm 0x100 and check if a nearby ldr-literal yields 0x20000000
hits=[]
for a in range(BASE+0x300, END-4, 4):
    w=u32(a)
    if (w & 0x0FF00000)==0x05800000 and (w&0xFFF)==0x100:  # str rd,[rn,#0x100]
        ok=False
        for b in range(a-0x40, a+8, 4):
            wb=u32(b)
            if (wb & 0x0FFF0000)==0x059F0000:
                imm=wb&0xFFF
                t=(b+8+imm)&0xFFFFFFFF if (wb>>23)&1 else (b+8-imm)&0xFFFFFFFF
                if BASE<=t<END-4 and u32(t)==0x20000000: ok=True; break
        if ok: hits.append(a)
print("str [rX,#0x100] with 0x20000000 base nearby:",["%08X"%x for x in hits])
for a in hits[:4]:
    show(a-0x18,0x28); print()
