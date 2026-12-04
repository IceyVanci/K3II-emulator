
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def W(a):
    o = a - BASE
    return int.from_bytes(img[o:o+4], "little")
print("== 0x026C2550 ==")
off = 0x026C2550 - BASE
for i in md.disasm(img[off:off+0x80], 0x026C2550):
    line = "  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str)
    if "[pc," in i.op_str or i.mnemonic in ("ldr", "str"):
        pass
    print(line)
