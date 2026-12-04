
import sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, end):
    off = start-BASE
    for i in md.disasm(img[off:end-BASE], start):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
dis(0x026EFB80, 0x026EFE20)
