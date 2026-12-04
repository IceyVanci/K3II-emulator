
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
o=[]
for i in md.disasm(bytes(IMG[0x024F4B80-BASE:0x024F4C10-BASE]),0x024F4B80):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
print("=== 显示编程循环 0x024F4B80..0x024F4C10 ===")
print("\n".join(o))
