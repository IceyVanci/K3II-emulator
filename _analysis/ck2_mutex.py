
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for name,a,n in [("0x0270C448",0x0270C448,0x50),("0x0270C3CC",0x0270C3CC,0x30),("0x0270C408",0x0270C408,0x30)]:
    print("=== %s ==="%name)
    o=[]
    for i in md.disasm(bytes(IMG[a-BASE:a-BASE+n]),a):
        o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(o)>=18: break
    print("\n".join(o))
    print("")
