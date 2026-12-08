
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
for a in (0x02A58FD0, 0x02752FA4, 0x0209C02C):
    off=a-BASE
    print("=== 0x%08X  off=0x%X  字节=%s" % (a, off, IMG[off:off+8].hex(" ")))
    n=0
    for i in md.disasm(bytes(IMG[off:off+0x40]), a):
        print("   0x%08X %-8s %s" % (i.address,i.mnemonic,i.op_str)); n+=1
        if n>=6: break
    print("   解得 %d 条" % n)
