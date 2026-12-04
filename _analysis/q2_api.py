
import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
a=0x0213EAA0; n=0x120
print("=== 事件 API 家族 0x0213EA90 起 ===")
for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
    print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
