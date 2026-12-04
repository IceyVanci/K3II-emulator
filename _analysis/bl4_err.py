
import struct, re
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
lo,hi=0x0212A9C8,0x0212AB44
print("=== 0x0212A9C8..0x0212AB44 内的 PC 相对字面量 ===")
for a in range(lo,hi,4):
    w=img32(a)
    if w is None: continue
    if (w & 0x0F7F0000)==0x051F0000 and ((w>>12)&0xF)!=0xF:
        if (w>>23)&1:
            lit=a+8+(w & 0xFFF)
            v=img32(lit)
            print("   0x%08X  ldr r%d,[pc] -> 字面量@0x%08X = 0x%08X"%(a,(w>>12)&0xF,lit,v or 0))
print("")
print("=== 0xFFEE0000 在镜像里的出现位置 ===")
needle=struct.pack("<I",0xFFEE0000)
i=0; hits=[]
while True:
    j=IMG.find(needle,i)
    if j<0: break
    hits.append(BASE+j); i=j+1
print("   %d 处: %s"%(len(hits),", ".join("0x%08X"%h for h in hits[:12])))
