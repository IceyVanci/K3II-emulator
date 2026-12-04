
import struct, collections
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def dev(v):
    return ((0xC0000000<=v<0xE0000000) or (0x20000000<=v<0x21000000) or
            (0x30000000<=v<0x31000000) or (0xF8000000<=v<0xFFFF0000) or
            (0xCF000000<=v<0xCF010000))
mdA=Cs(CS_ARCH_ARM,CS_MODE_ARM)
mdT=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
def scan(lo,hi):
    found=[]
    a=lo
    while a<hi-3:
        # ARM: ldr rX,[pc,#imm] (L=1, U=1, Rn=15)
        w=img32(a)
        if w is not None and (w & 0x0F7F0000)==0x051F0000 and ((w>>12)&0xF)!=0xF:
            d=w & 0xFFF
            lit=a+8+d
            v=img32(lit)
            if v is not None and dev(v): found.append((a,"ARM",v))
        a+=4
    return found
for name,lo,hi in [("display 0x02710000-0x02720000",0x02710000,0x02720000),
                   ("disp-near 0x02720000-0x02730000",0x02720000,0x02730000),
                   ("ui 0x02430000-0x02480000",0x02430000,0x02480000)]:
    f=scan(lo,hi)
    print("=== %s : %d ARM pc-relative device literals"%(name,len(f)))
    cnt=collections.Counter(v for _,_,v in f)
    for v,c in cnt.most_common(25):
        sites=[s for s,_,vv in f if vv==v][:3]
        print("    base 0x%08X  x%-3d  sites %s"%(v,c,", ".join("0x%08X"%s for s in sites)))
    print("")
