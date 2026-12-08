
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=False
for i in md.disasm(bytes(IMG[0x0282A940-BASE:0x0282AC54-BASE]),0x0282A940):
    print("0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
