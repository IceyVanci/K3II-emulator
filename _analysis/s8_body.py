
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
off = 0x0281EA10 - BASE
print("== 0x0281EA10 .. ==")
for i in md.disasm(img[off:off+0x30], 0x0281EA10):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
