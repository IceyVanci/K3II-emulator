
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for lbl,a,b in [("0xD0002020 轮询点",0x02703B70,0x02703BE0),("0x30013000 轮询点",0x02754DC0,0x02754E20)]:
    print("=== %s ==="%lbl)
    o=[]
    for i in md.disasm(bytes(IMG[a-BASE:b-BASE]),a):
        o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    print("\n".join(o))
    print("")
