
import sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    off = start - BASE
    out = []
    for i in md.disasm(img[off: off + n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out) >= n: break
    return "\n".join(out)

print("=== raw 0x02000038..0x02000060 ===")
print(img[0x38:0x60].hex(" "))
print()
print("=== reset 0x02000200 ===")
print(dis(0x02000200, 40))
print()
print("=== word at 0x02000040 ===")
import struct
for a in (0x02000034,0x02000038,0x0200003C,0x02000040,0x02000044):
    print("  [%08X] = %08X" % (a, struct.unpack_from("<I", img, a-BASE)[0]))
print()
print("=== 0x020B4D00..0x020B4D58 ===")
print(dis(0x020B4D00, 24))
