
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
start, end = 0x022ED46C, 0x022ED74C
off = start - BASE
n = 0
for i in md.disasm(img[off:end-start], start):
    if "blx" in i.mnemonic or i.mnemonic.startswith("bl"):
        print("   %08X  mnemonic=%-6r op=%r" % (i.address, i.mnemonic, i.op_str))
        n += 1
print("total bl/blx:", n)
