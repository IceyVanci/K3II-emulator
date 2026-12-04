
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for name,a,n in [("0x0212BCE0",0x0212BCE0,0x40),("0x0212BC90",0x0212BC90,0x50),("0x026D592C",0x026D592C,0x20),("0x026D5940",0x026D5940,0x20)]:
    print("=== %s ==="%name)
    o=[]
    for i in md.disasm(bytes(IMG[a-BASE:a-BASE+n]),a):
        o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(o)>=20: break
    print("\n".join(o))
    print("")
