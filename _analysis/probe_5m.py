
import sys
sys.path.insert(0, ".")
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
for tag, a, n in [("0x02120BE0", 0x02120BE0, 16),
                  ("0x02120C80", 0x02120C80, 16),
                  ("0x02121360", 0x02121360, 16),
                  ("0x021210C0", 0x021210C0, 16)]:
    print("=== %s ===" % tag); print(dis(a, n)); print()
