
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n, tag=""):
    out=["=== %s %08X ===" % (tag, start)]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-10s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n+1: break
    return "\n".join(out)
for a,t in ((0x02151EC0,"h6?"),(0x02152314,"h?"),(0x021524A8,"h?"),(0x02151800,"h?")):
    print(dis(a, 40, t)); print()
