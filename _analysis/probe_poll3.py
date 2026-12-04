
import sys, struct
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    return "\n".join(out)
print("=== 0x0272C760 .. 0x0272C828 ===")
print(dis(0x0272C760, 50))
print()
print("=== literal pool at 0x0272CE70 ===")
for a in range(0x0272CE60, 0x0272CE90, 4):
    print("  %08X = %08X" % (a, struct.unpack_from("<I", img, a-BASE)[0]))
