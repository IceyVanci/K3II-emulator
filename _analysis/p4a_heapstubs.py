
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dw(a): return struct.unpack_from("<I", img, a-BASE)[0]
def dis(start, end):
    for i in md.disasm(img[start-BASE:end-BASE], start):
        print("  %08X  %08X  %-8s %s" % (i.address, dw(i.address), i.mnemonic, i.op_str))
print("== 0x272CE90..0x272CF60 (heap syscall stubs) ==")
dis(0x0272CE90, 0x0272CF60)
print()
print("== 0x02517FB4 context (neighbour object 0x404A4628) ==")
dis(0x02517F90, 0x02517FD0)
