
import sys,re
sys.path.insert(0,r"_analysis")
from p6_lib2 import *
import struct
def litval(ad):
    w=int.from_bytes(IMG[ad-BASE:ad-BASE+4],"little")
    if (w & 0x0FFF0000)!=0x059F0000: return None
    imm=w&0xFFF
    t=(ad+8+imm)&0xFFFFFFFF if (w>>23)&1 else (ad+8-imm)&0xFFFFFFFF
    if BASE<=t<BASE+len(IMG): return u32v(t)
    return None
def u32v(t): return int.from_bytes(IMG[t-BASE:t-BASE+4],"little")
seq=walk(0x269A5C0,0x269AB00,stop_on_ret=False)
for ad,mn,ops in seq:
    if mn=="ldr" and "[pc" in ops:
        v=litval(ad)
        print("%08X: ldr %s   ; = %08X"%(ad,ops,v if v else 0))
    elif mn in ("str","ldr","ldrh","strh","strb","ldrb"):
        print("%08X: %-5s %s"%(ad,mn,ops))
