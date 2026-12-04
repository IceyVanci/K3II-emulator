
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
print("=== poll loop 0x0272C820 ===")
print(dis(0x0272C820, 22))
print()
print("=== find literal 0xF8102730 ===")
pat = struct.pack("<I", 0xF8102730)
i=-1; hits=[]
while True:
    i = img.find(pat, i+1)
    if i<0: break
    hits.append(BASE+i)
print("count", len(hits), ["%08X"%a for a in hits[:10]])
print()
print("=== find 0xF8102000 base literals ===")
for v in (0xF8102000, 0xF8102700, 0xF8102730):
    print("  %08X count=%d" % (v, img.count(struct.pack("<I", v))))
