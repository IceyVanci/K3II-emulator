import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x025605C0..0x02560870 (slot 77 polling code) ===")
for i in md.disasm(IMG[0x025605C0-BASE:0x025605C0-BASE+0x2B0], 0x025605C0):
    m=" <<<" if i.address in (0x025606D0,0x02560730,0x025607D0,0x02560840,0x02560864) else ""
    print("%08X: %-8s %s%s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str,m))
