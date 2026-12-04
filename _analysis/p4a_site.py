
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
print(dis(0x0272CED8, 60, "alloc wrapper"))
print()
print("=== literals 0x0272CF00..0x0272CF40 ===")
for a in range(0x0272CEF0, 0x0272CF40, 4):
    print("  [%08X] = %08X" % (a, u32(a)))
print()
print(dis(0x026EFC28, 50, "heap init / caller path"))
print()
print(dis(0x023003D8, 20, "factory loop"))
