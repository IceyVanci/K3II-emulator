
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def dis(lo, hi, label):
    print("=== %s  0x%08X..0x%08X ===" % (label, lo, hi))
    off = lo - BASE
    code = img[off:off+(hi-lo)]
    for i in md.disasm(code, lo):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
    print()

dis(0x02703A00, 0x02703B50, "vtable targets 0x02703A18/20/30, 0x02703B18/1C/2C/34")
dis(0x02703B50, 0x02703E00, "after vtable targets (callbacks 0x02703C78 etc)")
