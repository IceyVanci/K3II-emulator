
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
o=[]
for i in md.disasm(bytes(IMG[0x0212AAD0-BASE:0x0212AB40-BASE]),0x0212AAD0):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
print("=== 等待/阻塞包装 0x0212AAD0..0x0212AB40（LR=0x0212AB08 在这里）===")
print("\n".join(o))
