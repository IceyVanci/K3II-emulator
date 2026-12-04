
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(lo, hi, label):
    print("=== %s  0x%08X..0x%08X ===" % (label, lo, hi))
    off = lo - BASE
    for i in md.disasm(img[off:off+(hi-lo)], lo):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
    print()
dis(0x02712810, 0x02712840, "0x2712828 (called with size 0x3C)")
dis(0x0256B470, 0x0256B510, "0x256B480 / 0x256B4DC base ctor")
dis(0x02704030, 0x02704060, "lock/unlock 0x2704038 / 0x2704044")
dis(0x02703FF0, 0x02704030, "0x2703F6C literal pool owner")
