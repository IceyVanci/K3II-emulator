
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    off = start - BASE
    for i in md.disasm(img[off:off+n*4], start):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
print("== 0x02544CB4 (the real callee of all the thunks) ==")
dis(0x02544CB4, 24)
print()
print("== raw words ==")
off = 0x02544CB4 - BASE
for k in range(8):
    print("  %08X : %08X" % (0x02544CB4 + k*4, int.from_bytes(img[off+k*4:off+k*4+4], "little")))
