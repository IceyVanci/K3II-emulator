
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=30):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
print("=== 0x02672E00..0x02672E50 ===")
print("\n".join(dis(0x02672E00,0x50)))
print("")
print("=== 0x027DB330..0x027DB360（调用 svc 的地方）===")
print("\n".join(dis(0x027DB330,0x30)))
