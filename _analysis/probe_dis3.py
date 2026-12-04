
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
print("=== exception handlers 0x022EC130..0x022EC2D0 ===")
print(dis(0x022EC130, 108))
