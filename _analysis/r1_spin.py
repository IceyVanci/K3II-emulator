
import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
a=0x02120B40; n=0x140
print("=== 唤醒后卡住的忙等循环 0x02120B98 ===")
for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
    mark=" <<< 热 PC" if 0x02120BF0<=i.address<=0x02120C20 else ""
    print("%08X: %-8s %s%s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str, mark))
