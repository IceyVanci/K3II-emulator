
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, end, w=True):
    off = start-BASE
    for i in md.disasm(img[off:end-BASE], start):
        if w:
            print("  %08X  %08X  %-8s %s" % (i.address, struct.unpack_from("<I",img,i.address-BASE)[0], i.mnemonic, i.op_str))
        else:
            print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
print("== 0x2544CB4 dispatcher ==")
dis(0x2544CB4, 0x2544D40)
