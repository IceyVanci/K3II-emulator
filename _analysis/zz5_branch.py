
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("== 0x02137130 .. 0x02137240 ==")
off = 0x02137130 - BASE
for i in md.disasm(img[off:off+0x110], 0x02137130):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
