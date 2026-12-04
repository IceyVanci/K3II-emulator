
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dw(a): return struct.unpack_from("<I", img, a-BASE)[0]
def dis(start, end):
    for i in md.disasm(img[start-BASE:end-BASE], start):
        print("  %08X  %08X  %-8s %s" % (i.address, dw(i.address), i.mnemonic, i.op_str))
print("== 0x02712898 (memcpy?) ==")
dis(0x02712898, 0x027128D0)
print()
print("== 0x027126AC / 0x027126EC (guard?) ==")
dis(0x027126AC, 0x027126C0)
dis(0x027126EC, 0x02712700)
print()
print("== caller of accessor: 0x0250B9E0 ==")
dis(0x0250B9D0, 0x0250BA10)
print("== caller of accessor: 0x0250E4A0 ==")
dis(0x0250E4A0, 0x0250E4F0)
