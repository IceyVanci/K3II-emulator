
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
N=len(img)//4
def dw(a): return struct.unpack_from("<I", img, a-BASE)[0]
def dis(start, end):
    for i in md.disasm(img[start-BASE:end-BASE], start):
        print("  %08X  %08X  %-8s %s" % (i.address, dw(i.address), i.mnemonic, i.op_str))
print("== 0x022EC080..0x022EC150 ==")
dis(0x022EC080, 0x022EC150)
