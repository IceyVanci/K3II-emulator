
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for lbl,a,n in [("0x02666274 分配?",0x02666274,0x80),
                ("0x2754B10 取对象",0x02754B10,0x40),
                ("0x0272D94C 已看",0x0272D94C,0x10)]:
    print("=== %s ==="%lbl)
    o=[]
    for i in md.disasm(bytes(IMG[a-BASE:a-BASE+n]),a):
        o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
        if len(o)>=28: break
    print("\n".join(o))
    print("")
