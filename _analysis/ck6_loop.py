
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for lbl,a,n in [("0x02673C80",0x02673C80,0x50),("0x0258C2C0",0x0258C2C0,0x50),("0x025B0250",0x025B0250,0x40)]:
    print("=== %s ==="%lbl)
    o=[]
    for i in md.disasm(bytes(IMG[a-BASE:a-BASE+n]),a):
        o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(o)>=20: break
    print("\n".join(o))
    print("")
