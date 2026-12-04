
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
print("=== 0x0273CFF0 ===")
print(dis(0x0273CFF0, 30))
print()
print("=== dabt site 0x0252C4D0 ===")
print(dis(0x0252C4D0, 8))
print()
print("=== literals 0x3001xxxx ===")
for v in (0x30012000, 0x3001201C, 0x30010000, 0x30000000, 0x30011000):
    print("  %08X count=%d" % (v, img.count(struct.pack("<I", v))))
