
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail = True
def u32(a): return struct.unpack_from("<I", img, a-BASE)[0]
def dis(start, end, tag=""):
    out=["=== %s %08X..%08X ===" % (tag, start, end)]
    for i in md.disasm(img[start-BASE: end-BASE], start):
        out.append("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
    return "\n".join(out)
print(dis(0x0212E91C, 0x0212EA9C, "class 0x4D handler (full)"))
print()
# literal pool refs
for pc, off, reg in ((0x0212E938,-0x744,'r2'),(0x0212E948,0x3b0,'r0'),(0x0212E954,0x39c,'sb'),
                     (0x0212E9D8,0x324,'r0'),(0x0212E9C4,0x33c,'r0'),(0x0212EA0C,0x2f8,'r0'),
                     (0x0212EA5C,0x2ac,'r0'),(0x0212EA60,0x2ac,'r0')):
    a = (pc + 8 + off) & 0xFFFFFFFF
    print("  %08X: %s = [%08X] = %08X" % (pc, reg, a, u32(a)))
print()
print("=== A9 F-bit: more models ===")
