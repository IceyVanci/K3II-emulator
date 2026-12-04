
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
o=[]
for i in md.disasm(bytes(IMG[0x02673308-BASE:0x02673390-BASE]),0x02673308):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
print("=== 0x02673308..0x02673390（打印与重试）===")
print("\n".join(o))
print("")
print("=== 0x272D94C（分配状态查询）===")
o=[]
for i in md.disasm(bytes(IMG[0x272D94C-BASE:0x272D94C-BASE+0x40]),0x272D94C):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    if len(o)>=16: break
print("\n".join(o))
