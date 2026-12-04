
import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
a=0x02151B60; n=0xB0
for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
    mark=" <<< k=49 处" if i.address==0x02151BD8 else ""
    print("%08X: %-8s %s%s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str, mark))
