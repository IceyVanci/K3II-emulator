
import sys, struct
sys.path.insert(0, ".")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
for v in (0x40600800, 0x4060080C, 0x40600810, 0x4060081C, 0x40308020, 0x40600804):
    pat = struct.pack("<I", v)
    i=-1; hits=[]
    while True:
        i = img.find(pat, i+1)
        if i<0: break
        hits.append(BASE+i)
    print("%08X count=%d %s" % (v, len(hits), ["%08X"%a for a in hits[:8]]))
print()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    return "\n".join(out)
print("=== 0x022E81CC ===")
print(dis(0x022E81CC, 20))
print()
print("=== 0x022E7F40 ===")
print(dis(0x022E7F40, 20))
