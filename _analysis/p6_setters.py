
import sys,re
sys.path.insert(0,r"_analysis")
from p6_lib import *
calls=[0x24C53D0,0x24C53F4,0x24C5418,0x24C543C,0x24C5460,0x24C5484,0x24C54A8,0x24C54D4,0x24C5500,0x24C552C,0x24C5550,0x24C5564,0x24C5578,0x24C558C,0x24C55A0,0x24C55B4,0x24C5628,0x24C5864,0x24C5890,0x24C58BC,0x24C58DC,0x24C59A8,0x24C5A74,0x24C5AE0,0x24C5B4C,0x24C5BB8,0x24C5C24,0x24C5C90,0x24C5CFC,0x24C5D68]
def lit(a):
    w=u32(a)
    if (w & 0x0FFF0000)!=0x059F0000: return None
    imm=w&0xFFF
    return (a+8+imm)&0xFFFFFFFF if (w>>23)&1 else (a+8-imm)&0xFFFFFFFF
for c in calls:
    ins=list(dis(c,0x28))
    out=[]
    for ad,by,mn,ops,i in ins[:10]:
        if mn=="ldr" and "[pc" in ops:
            t=lit(ad)
            v=u32(t) if t and BASE<=t<END-4 else None
            out.append("BASE=%08X"%v if v is not None else "ldr?")
        elif re.match(r"^(ldr|str|ldrd|strd|ldrh|strh|ldrb|strb)\b",mn):
            out.append("%s %s"%(mn,ops))
        elif mn in ("bfi","ubfx","and","orr","bic","mov","cmp","add","lsr","lsl"):
            out.append("%s %s"%(mn,ops))
        elif mn=="bx": break
    print("%08X: %s"%(c," | ".join(out)))
