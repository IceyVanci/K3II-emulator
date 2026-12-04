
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
print("=== 等待助手 0x024FAC28 ===")
print("\n".join(dis(0x024FAC28,0x60)))
print("")
print("=== 0x024FAC10 ===")
print("\n".join(dis(0x024FAC10,0x40)))
print("")
print("=== 0x024FAC90 / 0x024FACA0 (锁) ===")
print("\n".join(dis(0x024FAC90,0x30)))
