
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for a1,a2,label in ((0x022EC204,0x022EC2A0,"SVC 处理 0x022EC204"),
                    (0x022EC154,0x022EC204,"未定义指令 0x022EC154")):
    print("=== %s ===" % label)
    for i in md.disasm(bytes(IMG[a1-BASE:a2-BASE]), a1):
        print("   0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
    print()
