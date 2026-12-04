
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n, tag=""):
    print("== %s 0x%08X ==" % (tag, start))
    off = start - BASE
    for i in md.disasm(img[off:off+n*4], start):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
dis(0x02703FF8, 24, "call site 0x0270404C")
dis(0x02703C60, 22, "callback 0x02703C78 region")
