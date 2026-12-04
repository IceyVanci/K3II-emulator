
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
print("=== 0x02815940..0x028159B0 原始字节 ===")
print(IMG[0x02815940-BASE:0x028159B0-BASE].hex(" "))
print("")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== ARM ===")
o=[]
for i in md.disasm(bytes(IMG[0x02815940-BASE:0x028159B0-BASE]),0x02815940):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
print("\n".join(o[:20]))
print("")
md2=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
print("=== Thumb ===")
o=[]
for i in md2.disasm(bytes(IMG[0x02815940-BASE:0x028159B0-BASE]),0x02815940):
    o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
print("\n".join(o[:20]))
print("")
print("=== 向量页 0x0170..0x01D0 ===")
print(IMG[0x170:0x1D0].hex(" "))
