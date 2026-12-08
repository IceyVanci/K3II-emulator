
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x022EC2A0..0x022EC380（svc 号 4..0x1B 的正常路径）===")
for i in md.disasm(bytes(IMG[0x022EC2A0-BASE:0x022EC380-BASE]), 0x022EC2A0):
    print("   0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
