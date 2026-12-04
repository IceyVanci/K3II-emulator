
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for t,name in [(0x02A4E37C,"(Icon Decoder)"),(0x02A4E38E,"(Font Decoder)")]:
    sites=[]
    needle=struct.pack("<I",t)
    i=0
    while True:
        j=IMG.find(needle,i)
        if j<0: break
        sites.append(BASE+j); i=j+1
    print("字面量 0x%08X %s 出现 %d 处: %s"%(t,name,len(sites),", ".join("0x%08X"%s for s in sites[:8])))
print("")
# 找引用这些字面量地址的 ldr（PC 相对）
def refs_to(addr):
    out=[]
    for o in range(0,N-3,4):
        w=struct.unpack_from("<I",IMG,o)[0]
        if (w & 0x0F7F0000)!=0x051F0000: continue
        if ((w>>12)&0xF)==0xF: continue
        if not ((w>>23)&1): continue
        lit=BASE+o+8+(w & 0xFFF)
        if lit==addr: out.append(BASE+o)
    return out
for a in (0x02A4E37C,0x02A4E38E):
    r=refs_to(a)
    print("引用字面量 0x%08X 的 ldr 指令: %d %s"%(a,len(r),", ".join("0x%08X"%x for x in r[:8])))
    if r:
        s=max(BASE,r[0]-0x30)
        out=[]
        for ins in md.disasm(bytes(IMG[s-BASE:s-BASE+0x80]),s):
            out.append("   0x%08X  %-9s %s"%(ins.address,ins.mnemonic,ins.op_str))
        print("\n".join(out[:28]))
        print("")
