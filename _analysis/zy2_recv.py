
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("== 0x0213E97C .. +0xa0 ==")
off = 0x0213E97C - BASE
for i in md.disasm(img[off:off+0xA0], 0x0213E97C):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
