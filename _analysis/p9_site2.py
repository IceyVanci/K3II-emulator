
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
print("== 0x02308210 .. 0x023082A0 (two svc sites) ==")
dis(0x02308210, 40)
