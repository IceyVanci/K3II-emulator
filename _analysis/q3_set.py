
import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
a=0x0213EBA4; n=0x110
print("=== 疑似 set-event 0x0213EBA4 ===")
for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
    print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
