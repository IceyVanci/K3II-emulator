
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

T=0x02A5463C
print("== template @ 0x02A5463C, 6*20 bytes ==")
for i in range(6):
    o = T + i*20
    b = img[o-BASE:o-BASE+20]
    w0,w1,w2,w3,w4 = struct.unpack("<5I", b)
    print("  +%02d  <%s>  %08X %08X %08X %08X %08X" % (i*20, b.hex(" "), w0,w1,w2,w3,w4))
print("  next 32 bytes after:", img[T-BASE+120: T-BASE+152].hex(" "))
print()
print("== 0x232B338 ==")
dis(0x232B338, 0x232B3C0)
print()
print("== 0x272CED8 (svc wrapper?) ==")
dis(0x272CED8, 0x272CF30)
