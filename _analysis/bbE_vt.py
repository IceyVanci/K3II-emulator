
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(IMG)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
print("=== more context before 0x02A59740 ===")
for k in range(-16,4):
    a=0x02A59720+k*4
    print("   0x%08X = 0x%08X"%(a,u32(a)))
print("")
def litrefs(val):
    out=[]
    for a in (val,val|1,val-1):
        needle=struct.pack("<I",a); i=0
        while True:
            j=IMG.find(needle,i)
            if j<0: break
            out.append((BASE+j,a)); i=j+1
    return out
for v in [0x02A59714,0x02A59718,0x02A5971C,0x02A59720,0x02A59724,0x02A59728,0x02A5972C,0x02A59730,0x02A59734,0x02A59738]:
    r=litrefs(v)
    print("literal refs to 0x%08X: %d %s"%(v,len(r),", ".join("0x%08X"%a for a,b in r[:6])))
print("")
print("=== strings at 0x02971A9C / 0x02971AA0 ===")
def cstr(a,n=40):
    o=a-BASE
    b=IMG[o:o+n]
    z=b.find(b"\x00")
    return b[:z if z>=0 else n]
for a in [0x02971A9C,0x02971AA0]:
    print("   0x%08X: %r"%(a,cstr(a)))
