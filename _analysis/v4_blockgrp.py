
import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
a=0x0213F340; n=0xE0
print("=== 阻塞助手群 0x0213F3D8 附近 ===")
for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
    m=""
    if i.address in (0x0213F3D8,0x0213F460,0x0213F4FC,0x0213F068): m=" <<<"
    print("%08X: %-8s %s%s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str, m))
