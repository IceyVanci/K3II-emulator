
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def IW(a):
    o = a - BASE
    return struct.unpack_from("<I", img, o)[0] if 0 <= o and o+4 <= len(img) else None
def dis(lo, hi, label):
    print("=== %s  0x%08X..0x%08X ===" % (label, lo, hi))
    off = lo - BASE
    for i in md.disasm(img[off:off+(hi-lo)], lo):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
    print()

print("=== vtable at 0x02A77394 (the +0x28 object's vptr) ===")
for a in range(0x02A77384, 0x02A773C0, 4):
    w = IW(a)
    tag = ""
    if 0x02000000 <= w < 0x0300F000: tag = "  <-- image ptr"
    print("  %08X = %08X%s" % (a, w, tag))
print()
dis(0x02308230, 0x02308280, "0x230823C / 0x2308264 (semaphore take/give)")
print()
print("=== vtable at 0x02A6E5E4 (class of registry pins 0..34) ===")
for a in range(0x02A6E5D4, 0x02A6E614, 4):
    w = IW(a)
    tag = "  <-- image ptr" if 0x02000000 <= w < 0x0300F000 else ""
    print("  %08X = %08X%s" % (a, w, tag))
