
import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
a=0x0213F040; n=0xA0
print("=== 通用唤醒 0x0213F068 附近 ===")
for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
    m=" <<<" if i.address==0x0213F068 else ""
    print("%08X: %-8s %s%s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str, m))
