
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=80):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
print("=== 0x20800500 的写点上下文 0x024F4050..0x024F40E0 ===")
print("\n".join(dis(0x024F4050,0x90)))
print("")
# 找所有直接引用 0x20800000/0x20800500 的代码
import re
targets=[0x20800000,0x20800500,0x20800600]
for t in targets:
    sites=[]
    needle=struct.pack("<I",t)
    i=0
    while True:
        j=IMG.find(needle,i)
        if j<0: break
        sites.append(BASE+j); i=j+1
    print("字面量 0x%08X 出现 %d 处: %s"%(t,len(sites),", ".join("0x%08X"%s for s in sites[:10])))
