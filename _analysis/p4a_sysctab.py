
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dw(a): return struct.unpack_from("<I", img, a-BASE)[0]
def dis(start, end):
    for i in md.disasm(img[start-BASE:end-BASE], start):
        print("  %08X  %08X  %-8s %s" % (i.address, dw(i.address), i.mnemonic, i.op_str))
print("== around 0x022E84C0 (lit 0x404A7AE0) ==")
dis(0x022E84C0, 0x022E8520)
print()
print("== around 0x022E8DC0 ==")
dis(0x022E8DC0, 0x022E8E20)
