
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def u32(a): return struct.unpack_from("<I", img, a-BASE)[0]
def dis(start, n, tag=""):
    out=["=== %s %08X ===" % (tag, start)]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-10s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n+1: break
    return "\n".join(out)
print(dis(0x02151EF0, 62, "svc6 core"))
print()
print("=== literal pool 0x02152230..0x021522B0 ===")
for a in range(0x02152230, 0x021522B0, 4):
    v = u32(a)
    note=""
    if 0x02000000 <= v < 0x03010000: note="  code"
    elif 0x40000000 <= v < 0x41000000: note="  RAM"
    print("  [%08X] = %08X%s" % (a, v, note))
