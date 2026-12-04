
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
def rd32(a):
    o = a - BASE
    return struct.unpack_from("<I", data, o)[0] if 0 <= o <= len(data)-4 else None
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(a, b, title):
    print("=== %s  %08X..%08X ===" % (title, a, b))
    p = a
    while p < b:
        got = False
        for i in md.disasm(data[p-BASE:p-BASE+4], p):
            print("%08X  %-8s %s" % (i.address, i.mnemonic, i.op_str)); got = True
        if not got:
            print("%08X  .word    0x%08X" % (p, rd32(p) or 0))
        p += 4
    print()

print("=== 字面量 0x40006944 出现在哪 ===")
for off in range(0, len(data)-4, 4):
    v = struct.unpack_from("<I", data, off)[0]
    if v == 0x40006944:
        print("  %08X" % (off+BASE))
print()

dis(0x02026B80, 0x02026C60, "register/alloc 0x02026B80-0x02026C60")
dis(0x02026C00, 0x02026C3C, "0x02026C00 registry getter")
