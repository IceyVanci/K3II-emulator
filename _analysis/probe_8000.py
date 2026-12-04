
import struct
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
print("=== 0x0213B040 ===")
print(dis(0x0213B040, 24))
print()
for v in (0x80000000, 0x80020000, 0x60000000, 0x90000000, 0xA0000000):
    print("  literal %08X count=%d" % (v, img.count(struct.pack("<I", v))))
print()
# who loads 0x80000000 nearby
i = -1
hits=[]
pat = struct.pack("<I", 0x80000000)
while True:
    i = img.find(pat, i+1)
    if i<0: break
    hits.append(BASE+i)
print("first 20 literal sites of 0x80000000:", ["%08X"%a for a in hits[:20]])
