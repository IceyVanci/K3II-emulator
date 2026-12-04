
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n, tag=""):
    out=["=== %s %08X ===" % (tag, start)]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
        if len(out)>=n+1: break
    return "\n".join(out)
print(dis(0x0212F638, 46, "block allocator"))
print()
print(dis(0x02570A60, 14, "next blocker site"))
