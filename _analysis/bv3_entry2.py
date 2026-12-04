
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
print("=== 0x02673390 起（最早到达 LV 门控的入口）===")
print("\n".join(dis(0x02673390,0x90)))
print("")
print("=== 调用点 0x02674394 / 0x026743B4 的上下文 ===")
print("\n".join(dis(0x02674330,0xA0)))
