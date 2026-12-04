import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x0256F5C0 request/DMA setup ===")
for i in md.disasm(IMG[0x0256F5C0-BASE:0x0256F5C0-BASE+0x90], 0x0256F5C0):
    m=" <<<" if i.address==0x0256F5E0 else ""
    print("%08X: %-8s %s%s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str,m))
