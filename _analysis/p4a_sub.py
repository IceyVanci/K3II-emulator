
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def u32(a): return struct.unpack_from("<I", img, a-BASE)[0]
def dis(start, n, tag=""):
    out=["=== %s %08X ===" % (tag, start)]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-10s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n+1: break
    return "\n".join(out)
print(dis(0x0212EA80, 10, "handler tail"))
print()
print(dis(0x026D592C, 14, "0x26d592c"))
print()
print(dis(0x0212BCE0, 16, "0x212bce0"))
print()
print(dis(0x0212BC90, 14, "0x212bc90"))
print()
print("=== literal pool 0x0212ECE0..0x0212ED20 ===")
for a in range(0x0212ECE0, 0x0212ED20, 4):
    v = u32(a)
    print("  [%08X] = %08X" % (a, v))
