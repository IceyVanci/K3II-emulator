
import sys, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = False
def dis(start, n, label=""):
    print("--- %s %08X ---" % (label, start))
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    print("\n".join(out))
    print()
dis(0x0256FB90, 40, "accessor family")
dis(0x0256D980, 40, "poll loop")
