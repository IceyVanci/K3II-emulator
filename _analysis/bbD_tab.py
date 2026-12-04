
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(IMG)
def u32(a):
    o=a-BASE
    if o<0 or o+4>N: return None
    return struct.unpack_from("<I",IMG,o)[0]
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
print("=== around 0x02A59740 (table holding 0x022ED700) ===")
for k in range(-8,16):
    a=0x02A59740+k*4
    print("   %+3d 0x%08X = 0x%08X"%(k,a,u32(a)))
print("")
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
for t in [0x022ED974,0x022ED8FC,0x022ED66C,0x022ED6D4,0x022ED5F0]:
    c=callers(t)
    print("callers of 0x%08X: %d  %s"%(t,len(c),", ".join("0x%08X"%x for x in c[:8])))
print("")
def litrefs(val):
    out=[]
    for a in (val,val|1,val-1):
        needle=struct.pack("<I",a); i=0
        while True:
            j=IMG.find(needle,i)
            if j<0: break
            out.append(BASE+j); i=j+1
    return out
for v in [0x022ED974,0x022ED8FC,0x022ED66C,0x022ED6D4]:
    r=litrefs(v); print("literal refs to 0x%08X: %d %s"%(v,len(r),", ".join("0x%08X"%x for x in r[:8])))
