
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("== around 0x024D9C24 (caller of the copy to 0x20A80000) ==")
off = 0x024D9BE0 - BASE
for i in md.disasm(img[off:off+0x90], 0x024D9BE0):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
