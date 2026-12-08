
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 服务分派 0x02136330 前 0x90 字节 ===")
for i in md.disasm(bytes(IMG[0x02136330-BASE:0x021363C0-BASE]), 0x02136330):
    print("   0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
