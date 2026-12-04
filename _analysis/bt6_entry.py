
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(start,nb,maxn=40):
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+nb]),start):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=maxn: break
    return out
print("=== LV 入口 0x0267372C 的调用者 0x026736E4..0x0267372C ===")
print("\n".join(dis(0x026736E4,0x48)))
print("")
print("=== 0x0267372C 起（LV 入口本体）===")
print("\n".join(dis(0x0267372C,0x40)))
