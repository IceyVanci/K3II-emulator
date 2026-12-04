
import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
a=0x0212AA20; n=0x120
print("=== 驱动等待设置处 0x0212AAF0 上下文 ===")
for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
    m=" <<<" if i.address in (0x0212AAF0,0x0212AB04) else ""
    print("%08X: %-8s %s%s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str, m))
