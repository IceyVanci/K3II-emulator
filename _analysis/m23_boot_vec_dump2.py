import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read(); BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.skipdata = True
for base in (0x02000418, 0x02020100):
    print("== 0x%08X ==" % base)
    off = base - BASE
    for i, ins in enumerate(md.disasm(img[off:off+0x60], base)):
        print("  0x%08X  %-7s %s" % (ins.address, ins.mnemonic, ins.op_str))
        if i > 14: break
    print()
