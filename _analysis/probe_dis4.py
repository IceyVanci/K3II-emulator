
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    out = []
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out) >= n: break
    return "\n".join(out)
def W(a): return struct.unpack_from("<I", img, a-BASE)[0]

print("=== caller of svc #5  0x022ECCE0..0x022ECD40 ===")
print(dis(0x022ECCE0, 40))
print()
print("=== dispatch table pointer ===")
print("  [0x022EC314] = %08X" % W(0x022EC314))
print("  [0x022EC318] = %08X" % W(0x022EC318))
print("  [0x022EC310] = %08X" % W(0x022EC310))
print()
print("=== panic path 0x022EC2E0..0x022EC340 ===")
print(dis(0x022EC2E0, 24))
