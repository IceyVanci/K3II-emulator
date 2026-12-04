
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, end):
    off = start-BASE
    for i in md.disasm(img[off:end-BASE], start):
        print("  %08X  %08X  %-8s %s" % (i.address, struct.unpack_from("<I",img,i.address-BASE)[0], i.mnemonic, i.op_str))
print("== SVC vector target 0x022EC204 ==")
dis(0x022EC204, 0x022EC2C0)
print()
print("== 0x022EBF00..0x022EBF60 (uses 0x804E0200) ==")
dis(0x022EBF00, 0x022EBF60)
