
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def u32(a): return struct.unpack_from("<I", img, a-BASE)[0]
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-10s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    return "\n".join(out)
print("=== SVC entry 0x022EC204 ===")
print(dis(0x022EC1E0, 130))
print()
print("=== literals 0x022EC300..0x022EC330 ===")
for a in range(0x022EC300, 0x022EC334, 4):
    print("  [%08X] = %08X" % (a, u32(a)))
