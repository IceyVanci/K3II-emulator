
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== put_string 0x027073A4 ===")
for i in md.disasm(bytes(IMG[0x027073A4-BASE:0x027073EC-BASE]), 0x027073A4):
    print("   0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
# 该字面量指向什么
import struct
for a in (0x027073E0, 0x027073E4, 0x027073E8):
    print("word@0x%08X = 0x%08X" % (a, struct.unpack_from("<I", IMG, a-BASE)[0]))
