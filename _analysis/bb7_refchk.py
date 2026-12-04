
import struct
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(IMG)
def refs(a):
    needle=struct.pack("<I",a)
    out=[]; i=0
    while True:
        j=IMG.find(needle,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out
for a in [0x02A68AB4,0x02A6A4A4,0x02A63550,0x02A58AF4,0x02A590A0,0x02A58AF4-4,0x02A58000,0x02A58A00,
          0x02A58AF0,0x02A5ADE8-4,0x029E42D8-4,0x02A6D940,0x02A678E0]:
    r=refs(a)
    print("0x%08X -> %d refs  %s"%(a,len(r),", ".join("0x%08X"%x for x in r[:6])))
print("")
# what is just before the vtable (type_info?) - dump 8 words before a UI vtable
for a in [0x02A58AF4,0x02A590A0,0x02A5ADE8,0x02A6A3F8]:
    print("--- around 0x%08X"%a)
    for k in range(-6,6):
        v=struct.unpack_from("<I",IMG,a-BASE+k*4)[0]
        print("   %+3d 0x%08X = 0x%08X"%(k,a+k*4,v))
