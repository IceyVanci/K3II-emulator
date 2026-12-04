
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
o=[]
for i in md.disasm(bytes(IMG[0x0212E980-BASE:0x0212E9E0-BASE]),0x0212E980):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
print("=== 0x0212E980..0x0212E9E0（0xFFE70000 前的那几条校验）===")
print("\n".join(o))
