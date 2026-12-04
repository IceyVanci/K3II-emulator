
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, end):
    print("-- %08X .. %08X" % (start,end))
    for i in md.disasm(img[start-BASE:end-BASE], start):
        print("  %08X  %08X  %-8s %s" % (i.address, struct.unpack_from("<I",img,i.address-BASE)[0], i.mnemonic, i.op_str))
dis(0x021282D0, 0x02128360)
dis(0x02120980, 0x021209D0)
dis(0x0212BC40, 0x0212BCA0)
