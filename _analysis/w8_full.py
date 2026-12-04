
import sys
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def W(a):
    return int.from_bytes(img[a-BASE:a-BASE+4], "little")
off = 0x0254BF6C - BASE
print("== full getter 0x0254BF6C ==")
for i in md.disasm(img[off:off+0x48], 0x0254BF6C):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
print()
print("literal [0x0254C6B8] = 0x%08X" % W(0x0254C6B8))
