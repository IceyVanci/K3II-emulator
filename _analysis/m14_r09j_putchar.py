
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== put_char 0x02707380 ===")
for i in md.disasm(bytes(IMG[0x02707380-BASE:0x027073A4-BASE]), 0x02707380):
    print("   0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
