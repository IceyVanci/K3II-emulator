
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=70):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
print("=== 0x023065E0..0x02306680 (0x20D40000 的使用者) ===")
print("\n".join(dis(0x023065E0,0xA0)))
print("")
print("=== 该函数起点附近找字符串 ===")
import re
seg=IMG[0x02300000-BASE:0x02320000-BASE]
strs=[(0x02300000+m.start(), m.group().decode("ascii","replace")) for m in re.finditer(rb"[ -~]{5,}",seg)]
for a,s in strs[:40]:
    print("   0x%08X  %s"%(a,s))
