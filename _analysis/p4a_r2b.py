
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for i in md.disasm(img[0x02712844-BASE:0x02712864-BASE], 0x02712844):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
