
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
o=[]
for i in md.disasm(bytes(IMG[0x02662C04-BASE:0x02662C04-BASE+0x100]),0x02662C04):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    if len(o)>=64: break
print("=== LVS 子对象绑定函数 0x02662C04 全文 ===")
print("\n".join(o))
