import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read(); BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.skipdata = True
off = 0x02000200 - BASE
for i, ins in enumerate(md.disasm(img[off:off+0x80], 0x02000200)):
    print("0x%08X  %-7s %s" % (ins.address, ins.mnemonic, ins.op_str))
    if i > 26: break
