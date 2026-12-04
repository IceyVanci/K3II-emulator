
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for lbl,a,n in [("0x0277F990 (Icon Decoder 引用附近)",0x0277F990,0x60),
                ("0x028C4210 (Font Decoder 引用附近)",0x028C4210,0x60)]:
    print("=== %s ==="%lbl)
    o=[]
    for i in md.disasm(bytes(IMG[a-BASE:a-BASE+n]),a):
        o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    print("\n".join(o))
    print("")
