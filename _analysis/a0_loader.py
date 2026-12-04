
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
dis(0x02021540, 0x02021568, "loader A 0x02021540")
dis(0x02021568, 0x020215D0, "loader B 0x02021568")
print("=== 表头之前：0x020D5230..0x020D5260 ===")
for a in range(0x020D5230, 0x020D5260, 4):
    print("  %08X = %08X" % (a, rd32(a) or 0))
