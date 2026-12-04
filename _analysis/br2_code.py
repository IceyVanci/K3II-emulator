
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
# 试 ARM 和 Thumb 两种
for mode,name in [(CS_MODE_ARM,"ARM"),(CS_MODE_THUMB,"Thumb")]:
    md=Cs(CS_ARCH_ARM,mode)
    start=0x028C4100
    out=[]
    for i in md.disasm(bytes(IMG[start-BASE:start-BASE+0x130]),start):
        out.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(out)>=48: break
    print("=== 0x028C4100 起（%s 解码）==="%name)
    print("\n".join(out))
    print("")
