
import sys, struct
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def W(a): return struct.unpack_from("<I", img, a-BASE)[0]
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    return "\n".join(out)

for v in (0x404A7A8C, 0x022EC314):
    pat = struct.pack("<I", v)
    i=-1; hits=[]
    while True:
        i = img.find(pat, i+1)
        if i<0: break
        hits.append(BASE+i)
    print("literal %08X count=%d sites=%s" % (v, len(hits), ["%08X"%a for a in hits[:12]]))
print()
print("=== what is at 0x022EC300..0x022EC330 (the pool region) ===")
for a in range(0x022EC300, 0x022EC330, 4):
    print("  %08X = %08X" % (a, W(a)))
