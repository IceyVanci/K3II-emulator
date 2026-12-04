
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=60):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
print("=== 另一个引用点 0x024F5020..0x024F50A0 ===")
print("\n".join(dis(0x024F5020,0x80)))
print("")
print("=== 0x024F4A80..0x024F4AC0（引用了 0x4041E880）===")
print("\n".join(dis(0x024F4A80,0x40)))
