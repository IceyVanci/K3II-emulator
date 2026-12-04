
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n, tag):
    print("== %s 0x%08X ==" % (tag, start))
    off = start - BASE
    k = 0
    for i in md.disasm(img[off:off+n*4], start):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
        k += 1
dis(0x02122A08, 20, "vtable[0]")
dis(0x02122A58, 20, "vtable[1]")
