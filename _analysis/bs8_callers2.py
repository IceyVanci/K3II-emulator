
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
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
print("=== 调用者 1: 0x024F3AD8 附近 ===")
print("\n".join(dis(0x024F3A80,0x80)))
print("")
print("=== 调用者 2: 0x024F48EC 附近 ===")
print("\n".join(dis(0x024F4890,0x80)))
