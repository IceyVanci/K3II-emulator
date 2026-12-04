
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def W(a):
    o = a - BASE
    return struct.unpack_from("<I", img, o)[0] if 0 <= o and o+4 <= len(img) else None
def dis(lo, hi, label):
    print("=== %s  0x%08X..0x%08X ===" % (label, lo, hi))
    off = lo - BASE
    for i in md.disasm(img[off:off+(hi-lo)], lo):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
    print()

print("pool literals used by the builder:")
for a in (0x02300F3C, 0x02300F40, 0x02300F44):
    print("  [0x%08X] = 0x%08X" % (a, W(a)))
print()
dis(0x0230083E0, 0x023008460, "builder setters 0x2308404/0x230840c/0x23083fc..0x2308434")
dis(0x0252C040, 0x0252C0E0, "ctor getters 0x252C050..0x252C0D4")
