
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    return "\n".join(out)
print("=== around 0x0213A91C ===")
print(dis(0x0213A8E0, 40))
print()
print("=== who writes 0x409F23F0? search literals near ===")
for v in (0x409F23F0, 0x409F0000, 0x40000000, 0x40800000, 0x41000000, 0x50000000):
    pat = struct.pack("<I", v)
    n = img.count(pat); print("  literal %08X count=%d" % (v, n))
