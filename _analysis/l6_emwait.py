
import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
a=0x0213E950; n=0x60
print("=== EMTsk 阻塞点附近 0x%08X ===" % a)
for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
    mark=" <<< 阻塞点" if i.address==0x0213E97C else ""
    print("%08X: %-8s %s%s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str, mark))
