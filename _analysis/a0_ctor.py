
import sys, os, struct, collections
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

dis(0x0209C3F0, 0x0209C4A0, "CSwitchService ctor 0x0209C40C")
dis(0x0209C1F0, 0x0209C2C0, "CSwitchService init 0x0209C210")

print("=== 字面量簇：0xFFF00000-0xFFFFFFFF 里出现的地址（出现次数>=2 或 就近 0xFFF5/0xFFF6/0xFFF8） ===")
cnt = collections.Counter()
for off in range(0, len(data)-4, 4):
    v = struct.unpack_from("<I", data, off)[0]
    if 0xFFF00000 <= v <= 0xFFFFFFFF:
        cnt[v] += 1
for v, c in sorted(cnt.items()):
    if c >= 2 or (v >> 16) in (0xFFF5, 0xFFF6, 0xFFF8, 0xFFF9, 0xFFFA):
        print("  0x%08X  x%d" % (v, c))
