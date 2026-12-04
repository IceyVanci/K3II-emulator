
import struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def find(w):
    pat = struct.pack("<I", w)
    idx = 0; out = []
    while True:
        i = img.find(pat, idx)
        if i < 0: break
        out.append(BASE + i)
        idx = i + 1
    return out

def ctx(a, before=6, after=4):
    s = max(0, a-BASE-before*4)
    out=[]
    for i in md.disasm(img[s: a-BASE+after*4], BASE+s):
        mark = ">>" if i.address == a else "  "
        out.append("%s%08X  %-8s %-8s %s" % (mark, i.address, i.bytes.hex(), i.mnemonic, i.op_str))
    return "\n".join(out)

for w in (0x404A7A8C, 0x4030832C, 0x40308000, 0x40308328):
    hits = find(w)
    print("### %08X  (%d hits)" % (w, len(hits)))
    for a in hits[:20]:
        print("  hit at %08X" % a)
    print()
