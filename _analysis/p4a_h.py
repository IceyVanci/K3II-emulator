
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def u32(a): return struct.unpack_from("<I", img, a-BASE)[0]
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n, tag=""):
    out=["=== %s %08X ===" % (tag, start)]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-10s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n+1: break
    return "\n".join(out)

print("check index math:")
print("  [0x02173A8C] (index 0x4D) = %08X" % u32(0x02173A8C))
print("  [0x02173958] (index 0)    = %08X" % u32(0x02173958))
print()
print("=== table @ 0x02173958, 0x80 entries ===")
for i in range(0, 0x80):
    a = 0x02173958 + i*4
    v = u32(a)
    tag = "code" if 0x02000000 <= v < 0x03010000 else ("NULL" if v==0 else "raw")
    if i < 12 or 0x48 <= i <= 0x52 or i in (0x70,0x71,0x7F):
        print("  [%02X] %08X -> %08X %s" % (i, a, v, tag))
print()
print(dis(0x0212E91C, 90, "handler"))
