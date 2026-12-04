import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x027073EC.. (command line reader?) ===")
for i in md.disasm(IMG[0x027073EC-BASE:0x027073EC-BASE+0x140], 0x027073EC):
    print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
