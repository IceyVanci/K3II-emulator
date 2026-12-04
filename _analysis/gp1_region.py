
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
print("=== 0x02544C80..0x02544D00 原始字节 ===")
print(IMG[0x02544C80-BASE:0x02544D00-BASE].hex(" "))
print("")
for mode,nm in ((CS_MODE_ARM,"ARM"),(CS_MODE_THUMB,"Thumb")):
    md=Cs(CS_ARCH_ARM,mode)
    a=0x02544C80
    if mode==CS_MODE_THUMB: a=0x02544C80
    print("=== 0x02544C80 起的 %s 反汇编 ==="%nm)
    o=[]
    for i in md.disasm(bytes(IMG[0x02544C80-BASE:0x02544D00-BASE]),a):
        o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    print("\n".join(o[:22]))
    print("")
