
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
off = 0x02122AA8 - BASE
print("== ISR for IRQ 27 at 0x02122AA8 ==")
n = 0
for i in md.disasm(img[off:off+0x120], 0x02122AA8):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
    n += 1
    if n > 60: break
print()
print("driver descriptor at 0x021534C4:")
o = 0x021534C4 - BASE
for k in range(0, 0x30, 4):
    print("   +0x%02X = 0x%08X" % (k, int.from_bytes(img[o+k:o+k+4], "little")))
