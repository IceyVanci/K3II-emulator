import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x02795594 (message receive?) ===")
for i in md.disasm(IMG[0x02795594-BASE:0x02795594-BASE+0xB0], 0x02795594):
    print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
